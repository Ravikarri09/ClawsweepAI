import logging
from logging.handlers import RotatingFileHandler


def configure_logging(config):
    directory = config.data_dir / 'logs'
    directory.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(directory / 'clawsweep.log', maxBytes=2_000_000, backupCount=4, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)sZ %(levelname)s %(name)s %(message)s'))
    import time
    handler.formatter.converter = time.gmtime
    logger = logging.getLogger('clawsweep')
    logger.setLevel(config['logging_level'])
    logger.addHandler(handler)
    logger.propagate = False
    return logger
