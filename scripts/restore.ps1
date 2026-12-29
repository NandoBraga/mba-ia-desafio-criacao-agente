Remove-Item -LiteralPath 'storage\aurora.db' -Force -ErrorAction SilentlyContinue
python -c "from app.db import init_db; init_db()"
