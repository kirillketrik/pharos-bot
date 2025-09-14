# Pharos Bot

**GitHub Repository**: [https://github.com/kirillketrik/pharos-bot](https://github.com/kirillketrik/pharos-bot)

Pharos Bot is a powerful, multi-threaded Python application designed to automate interactions with various DeFi (Decentralized Finance) protocols. It generates wallets from your seed phrases and allows for concurrent operations across them, each with its own configurable proxy and activity plan.

## ⚠️ Disclaimer

**USE AT YOUR OWN RISK.** This bot interacts with live smart contracts and handles cryptographic keys. Automation can lead to unexpected behavior, bugs, or network issues that could result in a **total loss of funds**.

- **Never share your private keys or seed phrases with anyone.** This project requires you to enter your seed phrases into the `seeds.json` file. Be aware of the security implications of storing this information on your machine.
- **Start with new wallets and small amounts of funds to understand the bot's behavior.**
- **Review the code before running it. You are solely responsible for any financial losses.**

---

## Features

- **Wallet Generation**: Automatically generates wallets from a list of seed phrases.
- **Multi-Wallet Processing**: Manages and runs tasks for multiple wallets concurrently.
- **Multi-Threading**: Utilizes threading to perform operations in parallel, maximizing efficiency.
- **Per-Wallet Proxy Support**: Assign unique HTTP proxies to each wallet for enhanced privacy and to avoid rate-limiting.
- **Customizable Activity Plans**: Define a specific sequence and frequency of actions for each wallet.
- **Detailed Console Logging**: Rich, color-coded output for monitoring bot activities in real-time.

### Supported Activities

- Daily Check-ins & Faucet Claims
- Token Swaps (e.g., Faroswap, Zenith)
- Liquidity Provision (e.g., Faroswap, Zenith)
- Auto-Staking
- Token Transfers
- Balance Checking

---

## Prerequisites

Before you begin, ensure you have the following installed:

- [Python](https://www.python.org/downloads/) (version 3.10+ recommended)
- [Poetry](https://python-poetry.org/docs/#installation) (for dependency management)

---

## Installation and Configuration

Follow these steps carefully to set up and run the bot.

### Step 1: Clone the Repository

```bash
git clone https://github.com/kirillketrik/pharos-bot.git
cd pharos-bot
```

### Step 2: Install Dependencies

Run the following command from the project root to install all necessary Python packages:

```bash
poetry install
```

### Step 3: Create `seeds.json`

This is the **most critical** step for setting up your wallets.

1.  In the root directory of the project, create a file named `seeds.json`.
2.  Inside this file, add a JSON list of your seed phrases.

**`seeds.json` Example:**

```json
[
  "your first twelve word seed phrase goes here",
  "your second seed phrase can go in this list"
]
```

The bot will use these seeds to derive the wallets it will operate on.

### Step 4: First Run (Wallet Generation)

Run the bot once to generate your wallet configuration file.

```bash
poetry run python main.py
```

This initial run will:
1.  Read your `seeds.json` file.
2.  Generate the corresponding wallets.
3.  Create a new file at `storage/wallets.json` containing the public details of your generated wallets, but with empty activity plans.

### Step 5: Configure Activity Plans in `wallets.json`

Now that your wallets are generated, you must tell the bot what to do with them.

1.  Open the newly created `storage/wallets.json` file.
2.  For each wallet, you will see an empty `"plan": {"items": []}` section.
3.  Populate the `items` list with the activities you want the bot to perform.

**`storage/wallets.json` Configuration Example:**

Below is an example of editing the generated file to add tasks for `wallet-01`.

```json
[
  {
    "name": "wallet-01",
    "private_key": "0x...", // This is managed by the bot
    "network": {
      "proxy": "http://user:pass@host:port" // (Optional) Add your proxy here
    },
    "plan": {
      "items": [
        {
          "activity": "SWAP_FARO",
          "config": {
            "from_token": "ETH",
            "to_token": "PHAR",
            "from_amount": 0.01
          },
          "todo": 5
        },
        {
          "activity": "LIQUIDITY_ZENITH",
          "config": {
            "token_a": "ETH",
            "token_b": "PHAR",
            "amount_a": 0.005
          },
          "todo": 2
        }
      ]
    }
  },
  {
    "name": "wallet-02",
    "private_key": "0x...", // This is managed by the bot
    "network": {
      "proxy": null
    },
    "plan": {
      "items": [] // This wallet will do nothing until its plan is configured
    }
  }
]
```

**Plan Field Explanations:**

- `network.proxy`: (Optional) You can add an HTTP proxy URL for each wallet. Set to `null` if not needed.
- `plan.items`: A list of activities to perform.
    - `activity`: The identifier for the activity. See `app/enums/activity_type.py` for all possible values (e.g., `SWAP_FARO`, `CHECK_IN_BITVERSE`).
    - `config`: Parameters specific to that activity.
    - `todo`: The number of times to perform this activity.

---

## Usage

After you have configured the activity plans in `storage/wallets.json`, run the bot again to start the operations.

```bash
poetry run python main.py
```

The bot will now execute the defined plans for each wallet. Watch the console for real-time progress.

To stop the bot, press `CTRL+C`.

---

## Project Structure

```
pharos-bot/
├── app/                # Core application logic
├── storage/            # Data storage directory
│   ├── contracts/      # Smart contract ABI JSON files
│   └── wallets.json    # (Bot-generated) Wallet configs and plans
├── main.py             # Main entry point of the application
├── seeds.json          # (User-created) Your secret seed phrases
└── README.md           # This file
```