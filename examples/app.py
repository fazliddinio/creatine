"""Demo application showcasing all Creatine framework features."""

from creatine import Creatine
from creatine.log import LoggingMiddleware
from creatine.middleware import Middleware

app = Creatine()


# --- Exception handler ---

def custom_exception_handler(req, resp, exception):
    resp.text = str(exception)
    resp.status_code = getattr(exception, 'status', 500)

app.add_exception_handler(custom_exception_handler)


# --- Routes ---

@app.route("/")
def home(request, response):
    response.text = "Hello from the Home Page"


@app.route("/about")
def about(request, response):
    response.text = "Hello from the About Page"


@app.route("/greeting/{name}")
def greeting(request, response, name):
    response.text = f"Hello, {name}"


@app.route("/sum/{num1:d}/{num2:d}")
def sum_numbers(request, response, num1, num2):
    total = int(num1) + int(num2)
    response.text = f"{num1} + {num2} = {total}"


@app.route("/book")
class BooksResource:
    def get(self, req, resp):
        resp.text = "Books GET Page"

    def post(self, req, resp):
        resp.text = "Endpoint to create a book"


@app.route("/json")
def json_handler(req, resp):
    resp.json = {"name": "creatine", "type": "framework"}


@app.route("/template")
def template_handler(req, resp):
    resp.html = app.template(
        "index.html", context={"name": "Fazliddin", "title": "Creatine Framework"}
    )


# --- Django-style route ---

def sample_handler(req, resp):
    resp.text = "sample"

app.add_route("/sample", handler=sample_handler)


# --- Built-in logging middleware ---

app.add_middleware(LoggingMiddleware)


# --- ASGI app (for uvicorn) ---

asgi_app = app.as_asgi()
