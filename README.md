# Income, Debt, and Mental Health

DATA 422 · Team 6  
Sofia Verissimo, Christine Yamamoto, and Ananay Joshi

## About the project

Our main question is whether states with higher incomes tend to report less frequent mental distress. We also included household debt and state price levels because income alone might not give us the full picture.

Our analysis uses multiple linear regression, random forest regression, and K-means clustering with data from 2024. The Shiny app brings the results together in four tabs: Overview, Explore states, Compare models, and Data table. You can compare states, switch between nominal and price-adjusted income, look at the model results, and filter the data.

These are comparisons between states, not individual people, so we cannot say that a certain income causes better or worse mental health.

## Running the app

All of the app files are in [Final](https://github.com/sofia-verissimo/Team6_Project/tree/master/Final). The folder includes the code, data, and map files needed to run it.

We tested the app with **Python 3.12** in GitHub Codespaces. On the `master` branch, click **Code > Codespaces > Create codespace on master**, then run these commands from the repository's root folder:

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

Once the server starts, open the **8000** link under **Ports**. Keep the port set to **HTTP** and **Private**. GitHub may ask you to sign in before opening a private preview.

The extra setting in the last command fixes the connection issue we ran into in Codespaces, where the page opened but the charts kept loading.

Leave the terminal running while using the app. When you're done, press **Ctrl+C** and stop the Codespace from the GitHub Codespaces page.

Local setup instructions, data sources, and more detail about the analysis are in [Final/README.md](Final/README.md).
