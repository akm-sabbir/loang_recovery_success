#!/usr/bin/python
import logging.config
import yaml
import logging
import codecs


def set_level(logger, level)-> None:
    logger.setLevel(level)


class Logger:

    def __init__(self):
        with codecs.open('logger_config.yaml', 'r', encoding="utf-8") as f:
            log_cfg = yaml.safe_load(f.read())
        logging.config.dictConfig(log_cfg)
        self.logger_dev = logging.getLogger('dev')
        self.logger_dev.propagate =  False
        self.logger_test = logging.getLogger("test")

    def  get_logger(self, types: str) -> logging:
        if types == 'test':
            return self.logger_test
        return  self.logger_dev

    def setLevel(self, level):
        pass


if __name__ == "__main__":
    def test():
        set_level(logging.INFO)
        Logger.logger_dev.info(" this is the correct information")
    test()