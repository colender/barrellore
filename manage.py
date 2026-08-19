#!/usr/bin/env python
"""Django's command-line utility. Run `python manage.py <command>` for everything:
migrations, dev server, admin user creation, custom commands, etc."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "barrel_ledger_project.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment? Run: pip install -r requirements.txt"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
