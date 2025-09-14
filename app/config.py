from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

STORAGE_DIR = BASE_DIR / "storage"
CONTRACT_DIR = STORAGE_DIR / "contracts"
STATS_FILE = STORAGE_DIR / "stats.json"
WALLETS_FILE = STORAGE_DIR / "wallets.json"

SEEDS_FILE = BASE_DIR / "seeds.json"
