import logging
import re
from collections import defaultdict
from urllib.parse import urljoin

import requests_cache
from tqdm import tqdm

from .configs import configure_argument_parser, configure_logging
from .constants import (BASE_DIR, DIR_NAME_DOWNLOADS,
                        MAIN_DOC_URL, PEP_URL, TAG_NOT_FOUND)
from .exceptions import ParserFindTagException, StructureError
from .outputs import control_output
from .utils import find_tag, get_soup


PARSER_STARTED = 'Парсер запущен!'
ARGS_LOGGED = 'Аргументы командной строки: {}'
PARSER_FINISHED = 'Парсер завершил работу.'
EXECUTION_ERROR = 'Ошибка при выполнении.'
UNEXPECTED_STATUS = 'Непредвиденный код статуса: {}'
STATUS_MISMATCH_HEADER = 'Несовпадающие статусы:\n'

WHATS_NEW_NO_SECTIONS = (
    'Не найдены секции «What\'s New» по селектору.')
SECTION_NO_A_TAG = (
    'В секции не найден корректный тег <a> с href. Пропускаем секцию: {}')
PAGE_LOAD_FAILED = (
    'Не удалось загрузить страницу: {}. Ошибка: {}')
TAGS_NOT_FOUND_ON_PAGE = (
    'На странице {} не найдены необходимые теги. Ошибка: {}')

SIDEBAR_NOT_FOUND = (
    'Не найден блок sidebar с классом sphinxsidebarwrapper')
ALL_VERSIONS_UL_NOT_FOUND = (
    'Не найден список версий (ul с текстом "All versions")')


def whats_new(session):
    """Парсер информации из статей о нововведениях в Python."""
    whats_new_url = urljoin(MAIN_DOC_URL, "whatsnew/")
    soup = get_soup(session, whats_new_url)

    a_tags = soup.select(
        "#what-s-new-in-python div.toctree-wrapper li.toctree-l1 a"
    )

    results = [("Ссылка на статью", "Заголовок", "Редактор, автор")]
    warnings_buffer = []
    errors_buffer = []

    for a_tag in tqdm(a_tags, desc='Обработка версий'):
        if not a_tag or 'href' not in a_tag.attrs:
            warnings_buffer.append(SECTION_NO_A_TAG.format(section=str(a_tag)))

        version_link = urljoin(whats_new_url, a_tag["href"])

        try:
            page_soup = get_soup(session, version_link)
            h1 = find_tag(page_soup, 'h1')
            dl = find_tag(page_soup, 'dl')
            dl_text = dl.get_text(separator=' ', strip=True)

            results.append((
                version_link,
                h1.get_text(strip=True),
                dl_text
            ))
        except ConnectionError as e:
            errors_buffer.append(
                PAGE_LOAD_FAILED.format(url=version_link, error=e))
        except ParserFindTagException as e:
            warnings_buffer.append(
                TAGS_NOT_FOUND_ON_PAGE.format(url=version_link, error=e))

    for msg in warnings_buffer:
        logging.warning(msg)
    for msg in errors_buffer:
        logging.error(msg)

    return results


def latest_versions(session):
    soup = get_soup(session, MAIN_DOC_URL)

    sidebar = soup.find('div', attrs={'class': 'sphinxsidebarwrapper'})
    if sidebar is None:
        raise ParserFindTagException(SIDEBAR_NOT_FOUND)

    ul_tags = sidebar.find_all('ul')

    found_ul = None
    for ul in ul_tags:
        if 'All versions' in ul.text:
            found_ul = ul
            break

    if found_ul is None:
        raise StructureError(ALL_VERSIONS_UL_NOT_FOUND)

    a_tags = found_ul.find_all('a')

    results = [('Ссылка на документацию', 'Версия', 'Статус')]
    pattern = r'Python (?P<version>\d\.\d+) \((?P<status>.*)\)'

    for a_tag in a_tags:
        text_match = re.search(pattern, a_tag.text)
        if text_match is not None:
            version, status = text_match.groups()
        else:
            version, status = a_tag.text, ''

        results.append((a_tag['href'], version, status))

    return results


def download(session):
    downloads_url = urljoin(MAIN_DOC_URL, 'download.html')
    soup = get_soup(session, downloads_url)

    link_tag = soup.select_one('table.docutils a[href$="text.zip"]')

    if link_tag is None or not link_tag.has_attr('href'):
        raise ParserFindTagException(
            TAG_NOT_FOUND.format(
                tag='a[href$="text.zip"]', attrs='table.docutils'))

    plain_text_link = link_tag['href']
    archive_url = urljoin(downloads_url, plain_text_link)
    filename = archive_url.split('/')[-1]

    downloads_dir = BASE_DIR / DIR_NAME_DOWNLOADS
    downloads_dir.mkdir(exist_ok=True)
    archive_path = downloads_dir / filename
    response = session.get(archive_url)
    with open(archive_path, 'wb') as file:
        file.write(response.content)


def pep(session):
    """Парсер информации из списка PEP и подсчёт статусов."""
    soup = get_soup(session, PEP_URL)

    pep_table = find_tag(soup, 'section', attrs={'id': 'numerical-index'})
    pep_table_data = find_tag(pep_table, 'tbody')
    pep_tags = pep_table_data.find_all('tr')

    status_sum = defaultdict(int)
    error_messages = []

    for pep_tag in tqdm(pep_tags, desc='Обработка PEP'):
        try:
            a_tag = find_tag(pep_tag, 'a')
            href = a_tag['href']
            pep_link = urljoin(PEP_URL, href)
            soup_pep = get_soup(session, pep_link)
        except ConnectionError as e:
            error_messages.append(
                f'Не удалось загрузить страницу PEP: {pep_link}\nОшибка: {e}')
        except ParserFindTagException as e:
            error_messages.append(
                f'Ошибка парсинга списка PEP (не найден тег): {pep_link}\n{e}')

        try:
            description = find_tag(
                soup_pep, 'dl', attrs={'class': 'rfc2822 field-list simple'}
            )
            td = description.find(string='Status')
            if td is None:
                raise StructureError('Не найдено поле "Status" в карточке PEP')

            status = (
                td.find_parent()
                .find_next_sibling()
                .text.strip()
            )
        except StructureError as e:
            error_messages.append(
                f'Ошибка парсинга PEP (не найден статус): {pep_link}\n{e}'
            )
        except Exception as e:
            error_messages.append(
                'Неизвестная ошибка при извлечении статуса PEP: '
                f'{pep_link}\n{e}'
            )

        status_sum[status] += 1

    if error_messages:
        logging.warning('\n'.join(error_messages))

    total_peps = sum(status_sum.values())

    return [
        ('Статус', 'Количество'),
        *((status, count) for status, count in status_sum.items()),
        ('Всего', total_peps),
    ]


MODE_TO_FUNCTION = {
    'whats-new': whats_new,
    'latest-versions': latest_versions,
    'download': download,
    'pep': pep,
}


def main():
    configure_logging()
    logging.info(PARSER_STARTED)

    arg_parser = configure_argument_parser(MODE_TO_FUNCTION.keys())
    args = arg_parser.parse_args()
    logging.info(ARGS_LOGGED.format(args))

    try:
        session = requests_cache.CachedSession()
        if args.clear_cache:
            session.cache.clear()

        parser_mode = args.mode
        results = MODE_TO_FUNCTION[parser_mode](session)

        if results is not None:
            control_output(results, args)
    except Exception:
        logging.exception(EXECUTION_ERROR, stack_info=True)
    logging.info(PARSER_FINISHED)


if __name__ == '__main__':
    main()
