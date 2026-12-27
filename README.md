# telegram-reg-date
Predict Telegram account creation date from its numeric ID.

[🇷🇺 Russian README](README_RU.md)

[☕ Buy me a coffee](https://t.me/xrocket?start=inv_SRAOIRsSoUUH68F)

[🌐 Try in browser](https://lozeep.github.io/telegram-reg-date/public/index.html)

---

[`scrape.py`](scrape.py) collects real registration dates from your Telegram dialogs into `dataset.json`. («first_name joined Telegram» messages)

[`TelegramRegDate.py`](TelegramRegDate.py) uses that dataset to predict the date for any other user ID. (lib)

## Install

```bash
pip install -r requirements.txt
```

## Setup

create a `.env` file next to the scripts:

```env
TELEGRAM_API_ID=123456
TELEGRAM_API_HASH=your_api_hash
TELEGRAM_SESSION=
DATASET_PATH=dataset.json
SCAN_HISTORY=true
```

## Scrape

```bash
python scrape.py
```

scans private chats, skips bots and saves user ids with registration dates to dataset.json. existing entries are preserved.

## Predict

Try:

```bash
python TelegramRegDate.py 9226466968 8000000000
```

```
9226466968 = 2026-12-14
8000000000 = 2025-11-21
```

in other scripts:

```python
from TelegramRegDate import TelegramRegDate, predict

model = TelegramRegDate()
print(model.predict(8000000000)) # "2025-11-21"

print(predict(8000000000))
```

custom dataset path or neighbour count:

```python
model = TelegramRegDate("other_dataset.json", k=20)
model.predict(8000000000, k=5)
```

`predict(user_id)` returns a `"YYYY-MM-DD"` string. If the ID is already in the
dataset, its exact date is returned.

## How the prediction works

the `dataset.json` file is loaded, and the data is sorted by ID. if the ID is found, the registration date is returned. if not, the `k` (default is 10) nearest IDs are identified, and the median of their corresponding dates is returned. since Telegram IDs increase over time, IDs that are close to one another also have dates that are close. using the median helps reduce the impact of outliers.

# Current dataset:
**2339 points**


## Notes

- The more chats you scrape, the better the predictions get.
- `session.session`, `TELEGRAM_SESSION` and `.env` can give full access to your
  Telegram account. keep them private and out of git!
