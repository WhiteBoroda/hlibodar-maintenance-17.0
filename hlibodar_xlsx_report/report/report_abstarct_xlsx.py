from string import ascii_uppercase
from odoo import api, models
from num2words import num2words

SPACE_NUMBER = 2

DATE_FORMAT = "%d.%m.%Y"
DATETIME_FORMAT = "%d.%m.%Y %H:%M:%S"


class ReportXlsxAbstract(models.AbstractModel):
    _inherit = "report.report_xlsx.abstract"

    @api.model
    def add_cell_space(self, cell_value, space_num=SPACE_NUMBER):
        return cell_value + space_num

    @api.model
    def get_param_or_empty(
        self, value, param=None, default="-", formating=None
    ):
        if param is not None and value and hasattr(value, param):
            value = getattr(value, param)
            if callable(value):
                value = value()
        if value and param in ("date", "datetime"):
            if not formating:
                formating = DATE_FORMAT if param == 'date' else DATETIME_FORMAT
            value = value.strftime(formating)
        return value or default

    @api.model
    def get_list_letters(self, start=0, stop=None):
        result = list(ascii_uppercase)[start:]
        if stop is not None:
            result = result[:stop]
        return result

    @api.model
    def get_num_to_words_repr(
        self, value, lang='uk', to='currency', currency='UAH'
    ) -> str:
        if to == 'currency':
            result = num2words(
                value, lang=lang, to='currency', currency=currency
            )
        else:
            result = num2words(value, lang=lang, to=to)
        return result
