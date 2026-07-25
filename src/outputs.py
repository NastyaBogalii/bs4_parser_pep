import csv
import datetime as dt
import logging

from prettytable import PrettyTable

from .constants import (
    BASE_DIR, DATETIME_FORMAT, DIR_NAME_RESULTS, OUTPUT_PRETTY,
    OUTPUT_FILE)

FILE_SAVED_LOG = 'Файл с результатами был сохранён: {path}'


def default_output(results, _cli_args=None):
    """Печатать список results построчно"""
    for row in results:
        print(*row)


def pretty_output(results, _cli_args=None):
    """Вывод результатов в формате PrettyTable"""
    table = PrettyTable()
    table.field_names = results[0]
    table.align = 'l'
    table.add_rows(results[1:])
    print(table)


def file_output(results, cli_args):
    """Сохранение результатов в csv файле"""
    results_dir = BASE_DIR / DIR_NAME_RESULTS
    results_dir.mkdir(exist_ok=True)
    parser_mode = cli_args.mode
    now_formatted = dt.datetime.now().strftime(DATETIME_FORMAT)
    file_name = f'{parser_mode}_{now_formatted}.csv'
    file_path = results_dir / file_name
    with open(file_path, 'w', encoding='utf-8', newline='') as f:
        csv.writer(f, dialect=csv.unix_dialect).writerows(results)

    logging.info(FILE_SAVED_LOG.format(path=file_path))


OUTPUT_HANDLERS = { 
    OUTPUT_PRETTY: pretty_output, 
    OUTPUT_FILE: file_output, 
    None: default_output, 
}


def control_output(results, cli_args):
    """Контроль отображения результатов парсинга"""
    OUTPUT_HANDLERS[cli_args.output](results, cli_args)
