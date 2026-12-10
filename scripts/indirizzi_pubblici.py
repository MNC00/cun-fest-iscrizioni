from urllib.parse import urlsplit


def url_base_https(url):
    try:
        parti = urlsplit(url)
        if (
            parti.scheme != "https"
            or not parti.hostname
            or parti.username is not None
            or parti.password is not None
            or parti.path not in ("", "/")
            or parti.query
            or parti.fragment
            or any(carattere.isspace() or carattere == "\\" for carattere in url)
            or "?" in url
            or "#" in url
        ):
            raise ValueError
        _ = parti.port
    except ValueError:
        raise ValueError("Indicare l'URL HTTPS base dell'app, senza credenziali, percorso o parametri") from None
    return url.rstrip("/")
