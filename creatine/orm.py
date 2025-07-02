"""Simple SQLite ORM for the Creatine framework.

Provides a declarative way to define database tables, create them,
and perform CRUD operations. Supports foreign key relationships.

Example:
    db = Database("./app.db")

    class Author(Table):
        name = Column(str)
        age = Column(int)

    class Book(Table):
        title = Column(str)
        author = ForeignKey(Author)

    db.create(Author)
    db.create(Book)

    author = Author(name="Jane", age=30)
    db.save(author)

    all_authors = db.all(Author)
    jane = db.get(Author, id=1)
"""

import inspect
import sqlite3
from typing import Any, Dict, List, Optional, Tuple, Type


class Database:
    """SQLite database connection and query interface.

    Args:
        path: Path to the SQLite database file.
    """

    def __init__(self, path: str) -> None:
        self.conn = sqlite3.Connection(path)

    @property
    def tables(self) -> List[str]:
        """List all table names in the database."""
        SELECT_TABLES_SQL = "SELECT name FROM sqlite_master WHERE type = 'table';"
        return [x[0] for x in self.conn.execute(SELECT_TABLES_SQL).fetchall()]

    def create(self, table: Type["Table"]) -> None:
        """Create a table in the database if it doesn't exist."""
        self.conn.execute(table._get_create_sql())

    def save(self, instance: "Table") -> None:
        """Insert a new row and set its id."""
        sql, values = instance._get_insert_sql()
        cursor = self.conn.execute(sql, values)
        instance._data['id'] = cursor.lastrowid
        self.conn.commit()

    def all(self, table: Type["Table"]) -> List["Table"]:
        """Fetch all rows from a table as model instances."""
        sql, fields = table._get_select_all_sql()

        result: List[Table] = []
        for row in self.conn.execute(sql).fetchall():
            instance = table()
            for field, value in zip(fields, row):
                if field.endswith('_id'):
                    field = field[:-3]
                    fk = getattr(table, field)
                    value = self.get(fk.table, id=value)
                setattr(instance, field, value)
            result.append(instance)

        return result

    def get(self, table: Type["Table"], id: int) -> "Table":
        """Fetch a single row by primary key.

        Raises:
            Exception: If no row exists with the given id.
        """
        sql, fields, params = table._get_select_where_sql(id=id)

        row = self.conn.execute(sql, params).fetchone()
        if row is None:
            raise Exception(f"{table.__name__} instance with id {id} does not exist")

        instance = table()
        for field, value in zip(fields, row):
            if field.endswith('_id'):
                field = field[:-3]
                fk = getattr(table, field)
                value = self.get(fk.table, id=value)
            setattr(instance, field, value)

        return instance

    def update(self, instance: "Table") -> None:
        """Update an existing row based on its id."""
        sql, values = instance._get_update_sql()
        self.conn.execute(sql, values)
        self.conn.commit()

    def delete(self, table: Type["Table"], id: int) -> None:
        """Delete a row by primary key."""
        sql, params = table._get_delete_sql(id)
        self.conn.execute(sql, params)
        self.conn.commit()


class Table:
    """Base class for ORM table definitions.

    Define columns as class attributes using Column() and ForeignKey().
    Instances represent individual rows.
    """

    def __init__(self, **kwargs: Any) -> None:
        self._data: Dict[str, Any] = {'id': None}

        for key, value in kwargs.items():
            self._data[key] = value

    def __getattribute__(self, key: str) -> Any:
        _data = super().__getattribute__('_data')
        if key in _data:
            return _data[key]
        return super().__getattribute__(key)

    def __setattr__(self, key: str, value: Any) -> None:
        super().__setattr__(key, value)
        if key in self._data:
            self._data[key] = value

    @classmethod
    def _get_create_sql(cls) -> str:
        CREATE_TABLE_SQL = "CREATE TABLE IF NOT EXISTS {name} ({fields});"
        fields = [
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
        ]

        for name, field in inspect.getmembers(cls):
            if isinstance(field, Column):
                fields.append(f"{name} {field.sql_type}")
            elif isinstance(field, ForeignKey):
                fields.append(f"{name}_id INTEGER")

        fields_str = ", ".join(fields)
        name = cls.__name__.lower()
        return CREATE_TABLE_SQL.format(name=name, fields=fields_str)

    def _get_insert_sql(self) -> Tuple[str, List[Any]]:
        INSERT_SQL = 'INSERT INTO {name} ({fields}) VALUES ({placeholders});'
        cls = self.__class__
        fields: List[str] = []
        placeholders: List[str] = []
        values: List[Any] = []

        for name, field in inspect.getmembers(cls):
            if isinstance(field, Column):
                fields.append(name)
                values.append(getattr(self, name))
                placeholders.append('?')
            elif isinstance(field, ForeignKey):
                fields.append(name + "_id")
                values.append(getattr(self, name).id)
                placeholders.append('?')

        sql = INSERT_SQL.format(
            name=cls.__name__.lower(),
            fields=", ".join(fields),
            placeholders=", ".join(placeholders),
        )

        return sql, values

    @classmethod
    def _get_select_all_sql(cls) -> Tuple[str, List[str]]:
        SELECT_ALL_SQL = 'SELECT {fields} FROM {name};'

        fields = ['id']
        for name, field in inspect.getmembers(cls):
            if isinstance(field, Column):
                fields.append(name)
            if isinstance(field, ForeignKey):
                fields.append(name + "_id")

        sql = SELECT_ALL_SQL.format(
            name=cls.__name__.lower(), fields=", ".join(fields)
        )

        return sql, fields

    @classmethod
    def _get_select_where_sql(cls, id: int) -> Tuple[str, List[str], List[int]]:
        SELECT_WHERE_SQL = 'SELECT {fields} FROM {name} WHERE id = ?;'
        fields = ['id']
        for name, field in inspect.getmembers(cls):
            if isinstance(field, Column):
                fields.append(name)
            if isinstance(field, ForeignKey):
                fields.append(name + '_id')

        sql = SELECT_WHERE_SQL.format(
            name=cls.__name__.lower(), fields=", ".join(fields)
        )
        params = [id]

        return sql, fields, params

    def _get_update_sql(self) -> Tuple[str, List[Any]]:
        UPDATE_SQL = 'UPDATE {name} SET {fields} WHERE id = ?'
        cls = self.__class__
        fields: List[str] = []
        values: List[Any] = []

        for name, field in inspect.getmembers(cls):
            if isinstance(field, Column):
                fields.append(name)
                values.append(getattr(self, name))
            elif isinstance(field, ForeignKey):
                fields.append(name + "_id")
                values.append(getattr(self, name).id)

        values.append(getattr(self, 'id'))

        sql = UPDATE_SQL.format(
            name=cls.__name__.lower(),
            fields=', '.join([f"{field} = ?" for field in fields]),
        )

        return sql, values

    @classmethod
    def _get_delete_sql(cls, id: int) -> Tuple[str, List[int]]:
        DELETE_SQL = 'DELETE FROM {name} WHERE id = ?'

        sql = DELETE_SQL.format(name=cls.__name__.lower())

        return sql, [id]


class Column:
    """Defines a column on a Table.

    Args:
        column_type: Python type (str, int, float, bytes, bool).
    """

    SQLITE_TYPE_MAP = {
        int: "INTEGER",
        float: "REAL",
        str: "TEXT",
        bytes: "BLOB",
        bool: "INTEGER",  # 0 or 1
    }

    def __init__(self, column_type: type) -> None:
        self.type = column_type

    @property
    def sql_type(self) -> str:
        """Return the SQLite type string for this column."""
        return self.SQLITE_TYPE_MAP[self.type]


class ForeignKey:
    """Defines a foreign key relationship to another Table.

    Args:
        table: The referenced Table class.
    """

    def __init__(self, table: Type[Table]) -> None:
        self.table = table
