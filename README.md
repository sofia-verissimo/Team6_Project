# Team6_Project
DATA 422 Team 6 - Income, Household Debt, and Mental Health

Sofia Verissimo, Christine Yamamoto, and Ananay Joshi

## Final Shiny application

The complete Python Shiny application is in [Final](Final/README.md). Keep the entire folder together, including `data/` and `www/`; uploading or downloading only the main Python file is not enough.

The application includes an overview, interactive state visualizations, model comparisons, and a searchable data table. State-level associations do not establish causation or describe an individual person's mental health.

## Run in GitHub Codespaces

1. Select the `master` branch on this repository.
2. Click **Code > Codespaces > Create codespace on master**.
3. In the Codespaces terminal, run the commands below. Python 3.12 was used for testing.

```bash
cd Final
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python verify_app.py
python -m shiny run --host 0.0.0.0 --port 8000 app.py
```

4. Open **Ports** and open port **8000** in the browser. Keep the server running during the test. The port can remain private.
5. After testing, stop the server with Ctrl+C and stop the Codespace from the GitHub Codespaces dashboard. Closing a browser tab does not immediately stop the Codespace. Codespaces usage is subject to the account's available quota.

For local installation, data sources, model details, and limitations, see [Final/README.md](Final/README.md).

## Assignment 6 submission

The GitHub folder link is:

https://github.com/sofia-verissimo/Team6_Project/tree/master/Final

Use the repository folder link for Canvas, not localhost or a temporary Codespaces preview address. This personal repository is not the DATA 422 organization repository; confirm the submission location with the instructor.
