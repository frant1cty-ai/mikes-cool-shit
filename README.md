# Mike's Cool Shit
A Vikings tracker with F1 news, made to be added to an iPhone Home Screen.

`update.yml` runs every 3 hours: `news.py` reads RSS headlines, `build.py` pulls NFL (nflverse) and F1 (f1db) data into `site/data.json`, then GitHub Pages publishes `site/`.

Setup: Settings > Pages > Source: GitHub Actions, then run the workflow once. On the iPhone, open the site in Safari, tap Share, then Add to Home Screen.
