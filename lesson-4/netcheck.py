import functools
import socket
import subprocess
import urllib.error
import urllib.request

API_URL: str = "https://api.neuraldeep.ru/v1/models"
API_IP: str = "91.210.169.63"


def check_api(timeout: float = 5.0) -> bool:
    req: urllib.request.Request = urllib.request.Request(API_URL, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=timeout):
            return True
    except urllib.error.HTTPError:
        return True
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def check_internet(timeout: float = 5.0) -> bool:
    try:
        with urllib.request.urlopen("https://ya.ru", timeout=timeout):
            return True
    except urllib.error.HTTPError:
        return True
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def find_gateway() -> tuple[str, int] | None:
    ps_script: str = (
        "Get-NetRoute -DestinationPrefix '0.0.0.0/0' | "
        "Where-Object { $_.InterfaceAlias -notmatch 'tun|Tailscale|vEthernet|Loopback' } | "
        "Sort-Object RouteMetric | Select-Object -First 1 | "
        'ForEach-Object { "$($_.NextHop) $($_.InterfaceIndex)" }'
    )

    try:
        proc: subprocess.CompletedProcess = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return None

    parts: list[str] = proc.stdout.split()
    if len(parts) < 2:
        return None

    try:
        return parts[0], int(parts[1])
    except ValueError:
        return None


def fix_route() -> bool:
    gw: tuple[str, int] | None = find_gateway()
    if gw is None:
        return False

    gateway: str = gw[0]
    if_index: int = gw[1]

    try:
        ip: str = socket.gethostbyname("api.neuraldeep.ru")
    except OSError:
        ip = API_IP

    ps_add: str = (
        "Start-Process route.exe -Verb RunAs -Wait -ArgumentList "
        f"'add {ip} mask 255.255.255.255 {gateway} metric 1 if {if_index}'"
    )

    try:
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", ps_add],
            timeout=120,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return False

    return check_api()


def ensure_api() -> bool:
    if check_api():
        print("API доступен, всё в порядке")
        return True

    print("API NeuralDeep недоступен")

    if not check_internet():
        print("Интернета нет вообще — проверьте подключение к сети.")
        return False

    print("Интернет работает, но API блокируется.")
    print("Похоже, VPN в режиме TUN (например, Happ) перехватывает трафик.")

    answer: str = input("Добавить маршрут в обход VPN? Появится окно UAC [да/Enter]: ")
    if answer.strip().lower() in ("да", "д", "y", "yes"):
        print("Добавляю маршрут... подтвердите запрос в окне UAC")
        if fix_route():
            print("Готово — API доступен!")
            return True
        print("Не получилось. Откройте PowerShell от имени администратора и выполните:")
    else:
        print("Хорошо. Исправить можно вручную, в PowerShell от администратора:")

    print(f"    route add {API_IP} mask 255.255.255.255 <адрес_роутера> metric 1")
    return False


def wrap(client, silent_ok: bool = True):
    """Оборачивает OpenAI-клиент: проверяет сеть до старта и страхует от VPN в процессе."""
    from openai import APIConnectionError, APITimeoutError

    if check_api():
        if not silent_ok:
            print("[NetCheck] API доступен, всё в порядке")
    elif not ensure_api():
        raise SystemExit(1)

    original_create = client.chat.completions.create

    @functools.wraps(original_create)
    def checked_create(*args, **kwargs):
        try:
            return original_create(*args, **kwargs)
        except (APIConnectionError, APITimeoutError):
            print("\n[NetCheck] Соединение с API оборвалось во время запроса...")
            if ensure_api():
                return original_create(*args, **kwargs)
            raise SystemExit(1)

    client.chat.completions.create = checked_create
    return client


if __name__ == "__main__":
    print("Проверяю API:", API_URL)

    if check_api():
        print("OK — API доступен")
    else:
        print("API недоступен")
        print("Интернет:", "есть" if check_internet() else "нет")
        print("Если интернет есть, а API нет — вероятно, виноват VPN (режим TUN).")
        print("Запустите ensure_api() или добавьте маршрут вручную (см. выше).")

