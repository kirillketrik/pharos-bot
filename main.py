import random
import threading
import time
from datetime import datetime
from typing import Union, List

from dishka import make_container
from requests.exceptions import ProxyError
from rich.console import Console

from app.activities.balance import BalanceActivity
from app.config import CONTRACT_DIR, WALLETS_FILE, STATS_FILE, SEEDS_FILE
from app.interfaces import *
from app.models import Wallet, FarmItem
from app.utils.activity import get_daily_activities, get_common_activities, get_activity
from app.utils.di import DefaultDependenciesProvider
from app.utils.exception import AlreadySignedInTodayError, FaucetAlreadyClaimedError, ActivityError, \
    UnsufficientBalanceError

console = Console()
print_lock = threading.Lock()
wallet_storage_lock = threading.Lock()
stats_storage_lock = threading.Lock()


def log_activity(activity_name: str, wallet: Wallet, result_or_exc: str):
    with print_lock:
        timestr = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        wallet_info = str(wallet)
        console.print(
            "[bold cyan] {}[/] | [bold yellow] {} | [bold magenta] {}[/] | {}".format(
                timestr, wallet_info, activity_name, result_or_exc
            )
        )


def random_pause(wallet: Wallet, min_pause: float, max_pause: float):
    pause = random.uniform(min_pause, max_pause)
    log_activity("Pause", wallet, f"{pause:.2f}s")
    time.sleep(pause)


def process_farm_item(
        farm_item: FarmItem,
        daily_activities: List[Activity],
        common_activities: List[Activity],
        wallet_storage: WalletStorage,
        stats_storage: StatsStorage
):
    wallet = farm_item.wallet
    daily_activities = daily_activities.copy()
    common_activities = common_activities.copy()

    plan_items = farm_item.plan.items
    random.shuffle(plan_items)

    if not farm_item.wallet.can_be_checked and len(plan_items) == 0:
        log_activity('Execution', wallet, 'finished')
        return

    random_pause(wallet, 20, 60)

    random.shuffle(daily_activities)

    if farm_item.wallet.can_be_checked:
        for daily_activity in daily_activities:
            try:
                result = daily_activity.execute(wallet=wallet)
                wallet.last_checked = datetime.now()
                with wallet_storage_lock:
                    wallet_storage.save(wallet)
                log_activity(daily_activity.__class__.__name__, wallet, result)
            except ActivityError as exc:
                if isinstance(exc, Union[AlreadySignedInTodayError, FaucetAlreadyClaimedError]):
                    wallet.last_checked = datetime.now()
                    with wallet_storage_lock:
                        wallet_storage.save(wallet)
                log_activity(daily_activity.__class__.__name__, wallet, exc)
            finally:
                pass
                random_pause(wallet, 30, 60)

    for plan_item in plan_items:
        activity = get_activity(plan_item=plan_item, activities=common_activities)
        stat = farm_item.get_stat(activity_type=plan_item.activity)

        if not stat or not activity: continue

        for _ in range(plan_item.todo):
            try:
                log_activity(plan_item.activity.value, wallet, "processing")
                result = activity.execute(wallet=wallet)
                log_activity(plan_item.activity.value, wallet, f"{stat.progress}: {result}")
                stat.completed += 1
                farm_item.stats.edit_activity(stat)
                with stats_storage_lock:
                    stats_storage.save(farm_item.stats)

                random_pause(wallet, 40, 120)
            except (ActivityError, ProxyError) as exc:
                log_activity(plan_item.activity.value, wallet, exc)
                if isinstance(exc, UnsufficientBalanceError):
                    break
                random_pause(wallet, 30, 40)

    log_activity('Execution', wallet, 'finished')


def run_task(farm_item, daily, common, wallet, stats):
    try:
        process_farm_item(farm_item, daily, common, wallet, stats)
    except RuntimeError as e:
        with print_lock:
            console.print(f"[bold red]Thread Exception:[/] {e}")


def main() -> None:
    container = make_container(DefaultDependenciesProvider(
        contract_dir=CONTRACT_DIR,
        wallets_file=WALLETS_FILE,
        stats_file=STATS_FILE,
        seeds_file=SEEDS_FILE
    ))

    with print_lock:
        console.rule('[Step 1] Preparing')

    # Storages
    wallet_storage: WalletStorage = container.get(WalletStorage)
    stats_storage: StatsStorage = container.get(StatsStorage)

    # Low level providers
    network_provider: NetworkProvider = container.get(NetworkProvider)
    web3_provider: Web3Provider = container.get(Web3Provider)
    contract_provider: ContractProvider = container.get(ContractProvider)

    # High level providers
    farm_items_provider: FarmItemsProvider = container.get(FarmItemsProvider)

    farm_items = farm_items_provider.get_farm_items()[:1]

    with print_lock:
        console.print(f"[bold orange]Loaded {len(farm_items)} wallets[/]")

    balance_activity = BalanceActivity(
        contract_provider=contract_provider,
        web3_provider=web3_provider,
    )

    for farm_item in farm_items:
        wallet = farm_item.wallet
        stats = farm_item.stats  # Assuming this method exists
        with print_lock:
            # balance = balance_activity.execute(wallet=wallet)
            console.rule(str(wallet))
            console.print(f"[bold magenta]Proxy:[/] {wallet.network.proxy or 'no'}")
            console.print(f"[bold magenta]Points:[/] {stats.points}")
            # console.print(f"[bold magenta]Balance:[/] {balance}")
            for stat in stats.activities:
                console.print(
                    f"[bold magenta]{stat.type.value}[/]: {stat.completed}")

    daily_activities = get_daily_activities(
        network_provider=network_provider
    )
    common_activities = get_common_activities(
        network_provider=network_provider,
        web3_provider=web3_provider,
        contract_provider=contract_provider
    )
    max_workers = len(farm_items)

    with print_lock:
        console.rule('[Step 2] Execution')
        console.print(f'[bold yellow] Workers created: {max_workers}[/]')

    threads = []
    for farm_item in farm_items:
        thread = threading.Thread(
            target=run_task,
            args=(farm_item, daily_activities, common_activities, wallet_storage, stats_storage)
        )
        threads.append(thread)
        thread.start()

    # Ожидание завершения всех потоков
    for thread in threads:
        thread.join()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        with print_lock:
            console.print("[yellow]\nInterrupted by user.[/]")
