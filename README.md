# Team6_Project
DATA 422 Team 6 - Income, Household Debt, and Mental Health

Sofia Verissimo, Christine Yamamoto, and Ananay Joshi

## Final Shiny application

The complete Python Shiny application is in [Final](Final/README.md). Keep the entire folder together, including `data/` and `www/`; uploading or downloading only the main Python file is not enough.

The application includes an overview, interactive state visualizations, model comparisons, and a searchable data table. State-level associations do not establish causation or describe an individual person's mental health.

## Run in GitHub Codespaces

1. Select the `master` branch on this repository.
2. Click **Code > Codespaces > Create codespace on master**.
3. In the Codespaces terminal, run the commands below. Use **Python 3.12**, which was used for testing; do not use the default `python3` if it points to a different version. The two `apt-get` commands install the virtual-environment support in the Ubuntu Codespaces image.

```bash
cd Final
sudo apt-get update
sudo apt-get install -y python3.12-venv
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python verify_app.py
SHINY_WEBSOCKET_ALLOWED_ORIGINS='http://localhost:8000' python -m shiny run --host 0.0.0.0 --port 8000 app.py
```

4. Open **Ports** and open port **8000** in the browser. Keep the protocol set to **HTTP** and the port visibility set to **Private**. Sign in to GitHub if prompted; a private preview is accessible only to its Codespace owner. Keep the server running during the test.
5. After testing, stop the server with Ctrl+C and stop the Codespace from the GitHub Codespaces dashboard. Closing a browser tab does not immediately stop the Codespace. Codespaces usage is subject to the account's available quota.

### If the page loads but the charts keep spinning

In our tested Codespace, the forwarding proxy changed the WebSocket origin to `http://localhost:8000`. Shiny rejected that connection with HTTP 403 until that exact origin was allowed. The launch command above includes the setting that resolved the issue. It applies only to that server process and leaves Shiny's origin validation enabled. Do not use a wildcard or turn origin checking off. If you change the port, update both `localhost:8000` and `--port 8000` to the same new port.

See [Posit's reverse-proxy guidance](https://docs.posit.co/announcements/posts/PSA-2026-0006.html) and [GitHub's port-forwarding instructions](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace).

For local installation, data sources, model details, and limitations, see [Final/README.md](Final/README.md).

## Assignment 6 submission

The GitHub folder link is:

https://github.com/sofia-verissimo/Team6_Project/tree/master/Final

Use the repository folder link for Canvas, not localhost or a temporary Codespaces preview address. This personal repository is not the DATA 422 organization repository; confirm the submission location with the instructor.
