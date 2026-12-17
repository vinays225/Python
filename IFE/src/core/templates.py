from fastapi.templating import Jinja2Templates

from src.core.csrf import csrf_token

templates = Jinja2Templates(directory="src/templates")
templates.env.globals["csrf_token"] = csrf_token

