import logging


class MetadataOnly(logging.Filter):
    def filter(self, record):
        record.msg = ""
        record.args = ()
        record.exc_info = record.exc_text = record.stack_info = None
        return True
