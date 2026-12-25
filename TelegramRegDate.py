import bisect
import json
from datetime import date
from pathlib import Path

DATASET_PATH = Path(__file__).with_name("dataset.json")

class TelegramRegDate:
    def __init__(self, dataset_path=DATASET_PATH, k=10):
        self.dataset_path = Path(dataset_path)
        self.k = k
        self.ids = []
        self.days = [] 
        self._load()

    def _load(self):
        if not self.dataset_path.exists():
            raise FileNotFoundError(
                f"Dataset not found: {self.dataset_path}. Run Scrape.py first."
            )

        with self.dataset_path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        entries = sorted(
            (int(entry["id"]), date.fromisoformat(entry["date"]).toordinal())
            for entry in data
        )

        self.ids = [user_id for user_id, _ in entries]
        self.days = [day for _, day in entries]

    def __len__(self):
        return len(self.ids)

    def _nearest(self, user_id, k):
        pos = bisect.bisect_left(self.ids, user_id)
        left = pos - 1
        right = pos
        picked = []

        while len(picked) < k and (left >= 0 or right < len(self.ids)):
            if left < 0:
                picked.append(right)
                right += 1
            elif right >= len(self.ids):
                picked.append(left)
                left -= 1
            elif user_id - self.ids[left] <= self.ids[right] - user_id:
                picked.append(left)
                left -= 1
            else:
                picked.append(right)
                right += 1

        return picked

    def predict(self, user_id, k=None):
        if not self.ids:
            raise ValueError("Dataset is empty")

        user_id = int(user_id)
        k = self.k if k is None else k
        k = max(1, min(k, len(self.ids)))

        pos = bisect.bisect_left(self.ids, user_id)
        if pos < len(self.ids) and self.ids[pos] == user_id:
            return date.fromordinal(self.days[pos]).isoformat()

        picked = self._nearest(user_id, k)
        days = sorted(self.days[i] for i in picked)

        middle = len(days) // 2
        if len(days) % 2:
            predicted = days[middle]
        else:
            predicted = round((days[middle - 1] + days[middle]) / 2)

        return date.fromordinal(predicted).isoformat()


def predict(user_id, dataset_path=DATASET_PATH, k=10):
    return TelegramRegDate(dataset_path, k=k).predict(user_id)


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python TelegramRegDate.py <user_id> [user_id ...]")
        raise SystemExit(1)
    model = TelegramRegDate()
    for arg in sys.argv[1:]:
        print(f"{arg} = {model.predict(arg)}")
