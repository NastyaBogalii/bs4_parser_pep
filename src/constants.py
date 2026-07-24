from pathlib import Path

MAIN_DOC_URL = 'https://docs.python.org/3/'
PEP_URL = 'https://peps.python.org/'

LOG_FORMAT = '%(asctime)s - [%(levelname)s] - %(message)s'
DT_FORMAT = '%d.%m.%Y %H:%M:%S'
DATETIME_FORMAT = '%Y-%m-%d_%H-%M-%S'

OUTPUT_PRETTY = 'pretty'
OUTPUT_FILE = 'file'
DIR_NAME_RESULTS = 'results'
DIR_NAME_LOGS = 'logs'
DIR_NAME_DOWNLOADS = 'downloads'

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / DIR_NAME_RESULTS
LOG_DIR = BASE_DIR / DIR_NAME_LOGS
DOWNLOADS_DIR = BASE_DIR / DIR_NAME_DOWNLOADS
LOG_FILE = LOG_DIR / 'parser.log'

TAG_NOT_FOUND = 'Не найден тег {tag} {attrs}'
BROKEN_URL = 'Возникла ошибка при загрузке страницы "{url}"'


EXPECTED_STATUS = {
    'A': ('Active', 'Accepted'),
    'D': ('Deferred',),
    'F': ('Final',),
    'P': ('Provisional',),
    'R': ('Rejected',),
    'S': ('Superseded',),
    'W': ('Withdrawn',),
    '': ('Draft', 'Active'),
}
