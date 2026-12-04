import logging
from logging.handlers import RotatingFileHandler

# server.log is capped: at 1 MB it is renamed to server.log.1 (and so on), and
# only the 3 most recent old files are kept, so at most about 4 MB on disk.
MAX_LOG_BYTES = 1_000_000
OLD_LOG_FILES_KEPT = 3


def setup_logger(name, log_file='server.log', level=logging.DEBUG):
    #create the custom logger :
    logger = logging.getLogger(name)

    #configure the custom logger :
    logger.setLevel(level)
    file_handler = RotatingFileHandler(log_file, maxBytes=MAX_LOG_BYTES, backupCount=OLD_LOG_FILES_KEPT)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
