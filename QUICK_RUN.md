# Quick Run Guide

## No need to activate venv manually!

Just use the run scripts:

### Run Web UI
```bash
./run_web.sh
```
Opens at: http://localhost:8000

### Run API Server
```bash
./run_api.sh
```

### Run Main System
```bash
./run.sh python main.py
```

### Run Any Python Command
```bash
./run.sh python -c "print('Hello')"
```

---

## Or use Python directly (venv auto-activated)

The scripts handle venv activation automatically. Just run:
- `./run_web.sh` - Web UI
- `./run_api.sh` - API server

That's it! No more `source venv/bin/activate` needed.


