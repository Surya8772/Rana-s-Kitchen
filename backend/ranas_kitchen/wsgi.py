"""WSGI config for ranas_kitchen project."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ranas_kitchen.settings")

application = get_wsgi_application()
