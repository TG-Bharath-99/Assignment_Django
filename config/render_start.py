"""Run migrations before replacing this process with Gunicorn on Render."""

import os
import subprocess
import sys


def main():
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True)
    bind = "0.0.0.0:" + os.environ.get("PORT", "10000")
    os.execv(sys.executable, [sys.executable, "-m", "gunicorn", "config.wsgi:application", "--bind", bind])


if __name__ == "__main__":
    main()
