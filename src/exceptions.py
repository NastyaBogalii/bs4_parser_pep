class ParserFindTagException(Exception):
    """Вызывается, когда парсер не может найти тег."""


class StructureError(Exception):
    """Структура страницы не соответствует ожидаемой."""