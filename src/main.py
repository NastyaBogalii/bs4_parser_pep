import logging
import re
from collections import defaultdict
from urllib.parse import urljoin

import requests_cache
from tqdm import tqdm

from .configs import configure_argument_parser, configure_logging
from .constants import (BASE_DIR, DIR_NAME_DOWNLOADS, EXPECTED_STATUS,
                        MAIN_DOC_URL, PEP_URL, TAG_NOT_FOUND)
from .exceptions import ParserFindTagException
from .outputs import control_output
from .utils import find_tag, get_soup


MSG_PARSER_STARTED = 'Парсер запущен!'
MSG_ARGS_LOGGED = 'Аргументы командной строки: {}'
MSG_PARSER_FINISHED = 'Парсер завершил работу.'
MSG_EXECUTION_ERROR = 'Ошибка при выполнении.'
MSG_UNEXPECTED_STATUS = 'Непредвиденный код статуса: {}'
MSG_STATUS_MISMATCH_HEADER = 'Несовпадающие статусы:\n'

MSG_WHATS_NEW_NO_SECTIONS = (
    'Не найдены секции «What\'s New» по селектору.')
MSG_SECTION_NO_A_TAG = (
    'В секции не найден корректный тег <a> с href. Пропускаем секцию: {}')
MSG_PAGE_LOAD_FAILED = (
    'Не удалось загрузить страницу: {}. Ошибка: {}')
MSG_TAGS_NOT_FOUND_ON_PAGE = (
    'На странице {} не найдены необходимые теги. Ошибка: {}')

MSG_SIDEBAR_NOT_FOUND = (
    'Не найден блок sidebar с классом sphinxsidebarwrapper')
MSG_ALL_VERSIONS_UL_NOT_FOUND = (
    'Не найден список версий (ul с текстом "All versions")')


def whats_new(session):
    """Парсер информации из статей о нововведениях в Python."""
    whats_new_url = urljoin(MAIN_DOC_URL, "whatsnew/")
    soup = get_soup(session, whats_new_url)
    sections_by_python = soup.select(
        "#what-s-new-in-python div.toctree-wrapper li.toctree-l1")

    if not sections_by_python:
        logging.warning(MSG_WHATS_NEW_NO_SECTIONS)
        return [("Ссылка на статью", "Заголовок", "Редактор, автор")]

    results = [("Ссылка на статью", "Заголовок", "Редактор, автор")]

    for section in tqdm(sections_by_python, desc='Обработка версий'):
        version_a_tag = section.find('a')
        if not version_a_tag or 'href' not in version_a_tag.attrs:
            logging.warning(MSG_SECTION_NO_A_TAG.format(section))
            continue

        version_link = urljoin(whats_new_url, version_a_tag["href"])

        try:
            page_soup = get_soup(session, version_link)
            h1 = find_tag(page_soup, "h1")
            dl = find_tag(page_soup, "dl")
            dl_text = dl.get_text(separator=" ", strip=True)

            results.append((
                version_link,
                h1.get_text(strip=True),
                dl_text
            ))

        except ConnectionError as e:
            logging.error(MSG_PAGE_LOAD_FAILED.format(version_link, e))
            continue

        except ParserFindTagException as e:
            logging.warning(MSG_TAGS_NOT_FOUND_ON_PAGE.format(version_link, e))
            continue

    return results


def latest_versions(session):
    soup = get_soup(session, MAIN_DOC_URL)

    sidebar = soup.find('div', attrs={'class': 'sphinxsidebarwrapper'})
    if sidebar is None:
        raise ParserFindTagException(MSG_SIDEBAR_NOT_FOUND)

    ul_tags = sidebar.find_all('ul')

    found_ul = None
    for ul in ul_tags:
        if 'All versions' in ul.text:
            found_ul = ul
            break

    if found_ul is None:
        raise ParserFindTagException(MSG_ALL_VERSIONS_UL_NOT_FOUND)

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
    """Парсер информации из списка PEP и проверка статусов."""
    soup = get_soup(session, PEP_URL)

    pep_table = find_tag(soup, 'section', attrs={'id': 'numerical-index'})
    pep_table_data = find_tag(pep_table, 'tbody')
    pep_tags = pep_table_data.find_all('tr')

    status_sum = defaultdict(int)
    error_messages = []

    for pep_tag in tqdm.tqdm(pep_tags, desc='Обработка PEP'):
        pep_abbr = find_tag(pep_tag, 'abbr')
        preview_status = pep_abbr.text[1:]

        a_tag = find_tag(pep_tag, 'a')
        href = a_tag['href']
        pep_link = urljoin(PEP_URL, href)

        soup_pep = get_soup(session, pep_link)

        description = find_tag(
            soup_pep, 'dl', attrs={'class': 'rfc2822 field-list simple'}
        )
        td = description.find(string='Status')
        status = td.find_parent().find_next_sibling().text.strip()

        try:
            expected_statuses = EXPECTED_STATUS[preview_status]
            if status not in expected_statuses:
                error_message = (
                    f'{MSG_STATUS_MISMATCH_HEADER}'
                    f'Ссылка: {pep_link}\n'
                    f'Статус в карточке: {status}\n'
                    f'Ожидаемые статусы: {expected_statuses}'
                )
                error_messages.append(error_message)
        except KeyError:
            logging.error(MSG_UNEXPECTED_STATUS.format(preview_status))

        status_sum[status] += 1

    if error_messages:
        logging.warning('\n'.join(error_messages))

    total_peps = sum(status_sum.values())

    return [
        ('Статус', 'Количество'),
        *((status, count) for status, count in status_sum.items()),
        ('Всего PEP', total_peps),
    ]


MODE_TO_FUNCTION = {
    'whats-new': whats_new,
    'latest-versions': latest_versions,
    'download': download,
    'pep': pep,
}


def main():
    configure_logging()
    logging.info(MSG_PARSER_STARTED)

    arg_parser = configure_argument_parser(MODE_TO_FUNCTION.keys())
    args = arg_parser.parse_args()
    logging.info(MSG_ARGS_LOGGED.format(args))

    try:
        session = requests_cache.CachedSession()
        if args.clear_cache:
            session.cache.clear()

        parser_mode = args.mode
        results = MODE_TO_FUNCTION[parser_mode](session)

        if results is not None:
            control_output(results, args)
    except Exception:
        logging.exception(MSG_EXECUTION_ERROR, stack_info=True)
    finally:
        logging.info(MSG_PARSER_FINISHED)


if __name__ == '__main__':
    main()
