from urllib.parse import urlunparse, quote_plus, urlparse

_DEFAULT_SCHEME = "http"


def normalize_proxy(raw: str | None) -> str | None:
    """
    Приводит разные варианты прокси-строк к одному виду:
        scheme://user:pass@host:port

    Поддерживаемые входные форматы
    --------------------------------
    1. host:port
    2. host:port:user:pass
    3. http(s)://host:port
    4. http(s)://host:port:user:pass
    5. socks5://user:pass@host:port   (остаётся как есть, только убеждаемся в корректности)

    Возвращает None, если на входе None или пустая строка.
    Выбрасывает ValueError при некорректном формате.
    """
    if not raw:
        return None

    raw = raw.strip()

    # -----------------------------------------------------------
    #  Если строка уже соответствует user:pass@host:port или host:port
    #  без префикса scheme – добавим его, чтобы urlparse не спутался
    # -----------------------------------------------------------
    if "://" not in raw:
        raw = f"{_DEFAULT_SCHEME}://{raw}"

    # -----------------------------------------------------------
    #  Разбираем URL
    # -----------------------------------------------------------
    parsed = urlparse(raw)

    scheme = parsed.scheme or _DEFAULT_SCHEME

    # socks5://user:pass@host:port  – уже в нормальном виде
    if parsed.username or parsed.password or "@" in parsed.netloc:
        host_port = f"{parsed.hostname}:{parsed.port}" if parsed.port else parsed.hostname
        userinfo = ""

        if parsed.username:
            # urlparse уже обработал user:pass@
            password = parsed.password or ""
            userinfo = f"{quote_plus(parsed.username)}:{quote_plus(password)}@"

        return urlunparse((scheme, f"{userinfo}{host_port}", "", "", "", ""))

    # -----------------------------------------------------------
    #  Обработка “host:port:user:pass” (после scheme)//...
    #  При таком раскладе urlparse кладёт всё в .path
    # -----------------------------------------------------------
    # Обрезаем возможный leading '/'
    remainder = parsed.path.lstrip("/") if parsed.netloc == "" else parsed.netloc
    parts = remainder.split(":")

    if len(parts) == 2:
        host, port = parts
        userinfo = ""
    elif len(parts) == 4:
        host, port, user, pwd = parts
        userinfo = f"{quote_plus(user)}:{quote_plus(pwd)}@"
    else:
        raise ValueError(f"Невалидная прокси-строка: {raw!r}")

    if not port.isdigit():
        raise ValueError(f"Порт должен быть числом в прокси-строке: {raw!r}")

    return f"{scheme}://{userinfo}{host}:{port}"


def build_proxy_config(proxy: str | None) -> dict[str, str]:
    """
    Превращает строку proxy в словарь, пригодный для requests.
    Возвращает {}, если proxy == None.
    """
    if not proxy:
        return {}

    # urlparse нужен для определения схемы (http / socks5 / https и т.д.)
    p = urlparse(proxy)
    return {
        "http": proxy,
        "https": proxy if p.scheme in {"http", "https"} else "",
    }
