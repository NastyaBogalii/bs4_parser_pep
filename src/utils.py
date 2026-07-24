from bs4 import BeautifulSoup
from requests import RequestException

from .constants import TAG_NOT_FOUND, BROKEN_URL
from .exceptions import ParserFindTagException


def get_response(session, url, encoding='utf-8'):
    """Перехват ошибки RequestException и возврат ответа."""
    try:
        response = session.get(url)
        response.encoding = encoding
        return response
    except RequestException as e:
        message = BROKEN_URL.format(url=url, error=str(e))
        raise ConnectionError(message) from e


def find_tag(soup, tag, attrs=None):
    """Поиск тега в супе и выброс исключения, если тег не найден."""
    search_attrs = attrs if attrs is not None else {}
    searched_tag = soup.find(tag, attrs=search_attrs)

    if searched_tag is None:
        display_attrs = 'None' if attrs is None else str(attrs)
        raise ParserFindTagException(
            TAG_NOT_FOUND.format(tag=tag, attrs=display_attrs))

    return searched_tag


def get_soup(session, url, parser='lxml'):
    """Получение BeautifulSoup-объекта из URL."""
    response = get_response(session, url)
    return BeautifulSoup(response.text, features=parser)
