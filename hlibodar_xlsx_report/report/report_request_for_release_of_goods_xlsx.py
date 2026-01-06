from odoo import models, api, fields

DATE_FORMAT = "%d.%m.%Y"


class RequestForReleaseOfGoodsXlsx(models.AbstractModel):
    _name = "report.report_xlsx.request_for_release_of_goods_xlsx"
    _inherit = "report.report_xlsx.abstract"
    _description = "Request for release of goods XLSX Report"

    @api.model
    def set_styles(self, workbook):
        # pylint: disable=R0914
        workbook.formats[0].set_font_size(10)
        workbook.formats[0].set_font('Arial')

        # pylint: disable=W0612
        right_center_bold_small = workbook.add_format({"bold": True, "align": "right", "valign": "vcenter", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 8})  # noqa: F841,E501
        right_center_small = workbook.add_format({"bold": False, "align": "right", "valign": "vcenter", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 8})  # noqa: F841,E501
        center_top_small = workbook.add_format({"align": "center", "valign": "top", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 8})  # noqa: F841,E501
        left_top_nine_border_bottom = workbook.add_format({"bottom": True, "align": "left", "valign": "top", 'text_wrap': True, 'font_name': 'Arial', 'font_size': 9})  # noqa: F841,E501
        left_bottom_arial_content = workbook.add_format({"align": "left", "valign": "bottom", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 10})  # noqa: F841,E501
        center_bottom_border = workbook.add_format({"border": 1, "align": "center", "valign": "bottom", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 10})  # noqa: F841,E501
        right_bottom_content = workbook.add_format({"bold": False, "align": "right", "valign": "bottom", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 10})  # noqa: F841,E501
        border_left_top_bottom_empty = workbook.add_format({"align": "left", "valign": "bottom", 'text_wrap': False, 'top': True, 'left': True, 'bottom': True})  # noqa: F841,E501
        border_right_top_bottom_empty = workbook.add_format({"align": "left", "valign": "bottom", 'text_wrap': False, 'top': True, 'right': True, 'bottom': True})  # noqa: F841,E501
        center_bottom_big = workbook.add_format({"bold": True, "align": "center", "valign": "bottom", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 12})  # noqa: F841,E501
        table_header = workbook.add_format({"border": 1, "align": "center", "valign": "vcenter", 'text_wrap': True, 'font_name': 'Arial', 'font_size': 9})  # noqa: F841,E501
        table_content_center_arial_nine = workbook.add_format({"border": 1, "align": "center", "valign": "vcenter", 'text_wrap': True, 'font_name': 'Arial', 'font_size': 9})  # noqa: F841,E501
        left_bottom_arial_content_nine = workbook.add_format({"align": "left", "valign": "bottom", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 9})  # noqa: F841,E501
        left_bottom_arial_content_nine_border_bottom = workbook.add_format({"bottom": True, "align": "left", "valign": "bottom", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 9})  # noqa: F841,E501
        table_content_left_calibri = workbook.add_format({"border": 1, "align": "left", "valign": "top", 'text_wrap': False, 'font_size': 10})  # noqa: F841,E501
        table_content_center_arial_small = workbook.add_format({"border": 1, "align": "center", "valign": "top", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 8})  # noqa: F841,E501
        table_content_left_arial_small = workbook.add_format({"border": 1, "align": "left", "valign": "top", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 8})  # noqa: F841,E501
        table_content_right_arial_small = workbook.add_format({"border": 1, "align": "right", "valign": "top", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 8})  # noqa: F841,E501
        table_content_left = workbook.add_format({"border": 1, "align": "left", "valign": "top", 'text_wrap': False, 'font_size': 10})  # noqa: F841,E501
        table_content_right = workbook.add_format({"border": 1, "align": "right", "valign": "top", 'text_wrap': False, 'font_size': 10})  # noqa: F841,E501
        left_top_arial_content_nine = workbook.add_format({"align": "left", "valign": "top", 'text_wrap': False, 'font_name': 'Arial', 'font_size': 9})  # noqa: F841,E501
        center_top = workbook.add_format({"align": "center", "valign": "top", 'text_wrap': False, 'font_size': 10})  # noqa: F841,E501
        # pylint: enable=W0612

        styles = {
            "right_center_bold_small": workbook.formats[2],
            "right_center_small": workbook.formats[3],
            "center_top_small": workbook.formats[4],
            "left_top_nine_border_bottom": workbook.formats[5],
            "left_bottom_arial_content": workbook.formats[6],
            "center_bottom_border": workbook.formats[7],
            "right_bottom_content": workbook.formats[8],
            "border_left_top_bottom_empty": workbook.formats[9],
            "border_right_top_bottom_empty": workbook.formats[10],
            "center_bottom_big": workbook.formats[11],
            "table_header": workbook.formats[12],
            "table_content_center_arial_nine": workbook.formats[13],
            "left_bottom_arial_content_nine": workbook.formats[14],
            "left_bottom_arial_content_nine_border_bottom":
                workbook.formats[15],
            "table_content_left_calibri": workbook.formats[16],
            "table_content_center_arial_small": workbook.formats[17],
            "table_content_left_arial_small": workbook.formats[18],
            "table_content_right_arial_small": workbook.formats[19],
            "table_content_left": workbook.formats[20],
            "table_content_right": workbook.formats[21],
            "left_top_arial_content_nine": workbook.formats[22],
            "center_top": workbook.formats[23],
        }
        return styles

    @api.model
    def set_column_width(self, sheet):
        sheet.set_column("A:A", 1.1)
        sheet.set_column("B:B", 10.1)
        sheet.set_column("C:C", 8.9)
        sheet.set_column("D:D", 35.9)
        sheet.set_column("E:E", 10.7)
        sheet.set_column("F:F", 6.4)
        sheet.set_column("G:G", 13.7)
        sheet.set_column("H:H", 10.4)
        sheet.set_column("I:I", 10.9)
        sheet.set_column("J:J", 8.1)
        sheet.set_column("K:K", 9.7)
        sheet.set_column("L:L", 10.9)
        sheet.set_column("M:M", 9.4)
        sheet.set_column("N:N", 11.7)

    @api.model
    def set_row_height(self, workbook, sheet):
        sheet.set_row(0, 10.5)
        sheet.set_row(1, 10.5)
        sheet.set_row(2, 12.0)
        sheet.set_row(3, 10.5)
        sheet.set_row(4, 10.5)
        sheet.set_row(5, 12.75)
        sheet.set_row(6, 10.5)
        sheet.set_row(7, 15.75)
        sheet.set_row(8, 15.75)
        sheet.set_row(9, 10.5)
        sheet.set_row(10, 12.0)
        sheet.set_row(11, 12.0)
        sheet.set_row(12, 12.0)
        sheet.set_row(13, 10.5)
        sheet.set_row(14, 12.0)
        sheet.set_row(15, 10.5)
        sheet.set_row(16, 12.0)
        sheet.set_row(17, 10.5)
        sheet.set_row(18, 24.0)
        sheet.set_row(19, 69.0)

    def get_operation_type(self):
        """ That report is used for another reports,
        so type method can be overwritten if needed"""
        return "Відпуск"

    def set_header(self, workbook, sheet, styles, obj):
        company_name = self.get_param_or_empty(
            obj.company_maintenance_request_id.name
        )
        enterprise_code = self.get_param_or_empty(
            obj.company_maintenance_request_id.partner_id.enterprise_code
        )
        document_number = "-"
        today = self.get_param_or_empty(
            fields.Datetime.now(), "date", formating=DATE_FORMAT
        )
        operation_type = self.get_operation_type()
        document_name = self.get_param_or_empty(obj.name)
        employee_name = self.get_param_or_empty(obj.employee_id.name)

        sheet.write("N1", "Типова форма № М-11",
                    styles['right_center_bold_small'])
        sheet.write("N3", "Затверджена наказом Мінстату ",
                    styles['right_center_small'])
        sheet.write("N4", "України від 21.06.96 р. № 193",
                    styles['right_center_small'])
        sheet.merge_range("B3:J3", company_name,
                          styles["left_top_nine_border_bottom"])
        sheet.merge_range("B4:H4", "(підприємство, організація)",
                          styles["center_top_small"])
        sheet.write("B6", "Ідентифікаційний код ЄДРПОУ",
                    styles['left_bottom_arial_content'])
        sheet.merge_range("E6:G6", enterprise_code,
                          styles["center_bottom_border"])
        sheet.write("L6", "Код за УКУД", styles['right_bottom_content'])
        sheet.write("M6", "", styles['border_left_top_bottom_empty'])
        sheet.write("N6", "", styles['border_right_top_bottom_empty'])
        sheet.merge_range("B8:N8", "НАКЛАДНА-ВИМОГА ",
                          styles["center_bottom_big"])
        sheet.merge_range("B9:N9",
                          "на відпуск (внутрішнє переміщення) матеріалів",
                          styles["center_bottom_big"])

        sheet.merge_range("E11:F12", "Номер документа", styles["table_header"])
        sheet.merge_range("G11:H12", "Дата складання", styles["table_header"])
        sheet.merge_range("I11:N11", "Код", styles["table_header"])
        sheet.merge_range("I12:J12", "виду операції", styles["table_header"])
        sheet.merge_range("K12:L12", "відправника", styles["table_header"])
        sheet.merge_range("M12:N12", "одержувача", styles["table_header"])

        sheet.merge_range("E13:F13", document_number, styles["table_header"])
        sheet.merge_range("G13:H13", today, styles["table_header"])
        sheet.merge_range("I13:J13", operation_type, styles["table_header"])
        sheet.merge_range("K13:L13", "",
                          styles["table_content_center_arial_nine"])
        sheet.merge_range("M13:N13", "",
                          styles["table_content_center_arial_nine"])

        sheet.write("B15", "Підстава",
                    styles['left_bottom_arial_content_nine'])
        sheet.write("B17", "Кому", styles['left_bottom_arial_content_nine'])
        sheet.write("G17", "Через кого",
                    styles['left_bottom_arial_content_nine'])
        sheet.merge_range("C15:N15", document_name, styles[
            'left_bottom_arial_content_nine_border_bottom'])
        sheet.merge_range("C17:F17", employee_name, styles[
            'left_bottom_arial_content_nine_border_bottom'])
        sheet.merge_range("H17:N17", "", styles[
            'left_bottom_arial_content_nine_border_bottom'])

    @api.model
    def set_operation_headers(self, workbook, sheet, styles, obj):
        # amount = 1
        sheet.merge_range("B19:C19", "Кореспондуючий рахунок",
                          styles["table_header"])
        sheet.merge_range("D19:E19", "Матеріальні цінності",
                          styles["table_header"])
        sheet.merge_range("F19:G19", "Одиниця виміру", styles["table_header"])
        sheet.merge_range("H19:I19", "Кількість", styles["table_header"])
        sheet.write("B20", "рахунок, субрахунок", styles["table_header"])
        sheet.write("C20", "код аналітичного обліку", styles["table_header"])
        sheet.write("D20", "найменування,\n сорт, розмір, марка",
                    styles["table_header"])
        sheet.write("E20", "номен-\nклатурний номер", styles["table_header"])
        sheet.write("F20", "код", styles["table_header"])
        sheet.write("G20", "найменування", styles["table_header"])
        sheet.write("H20", "відправ-\nлено (належить відпустити, затребувано)",
                    styles["table_header"])
        sheet.write("I20", "прийнято (відпущено)", styles["table_header"])
        sheet.merge_range("J19:J20", "Ціна", styles["table_header"])
        sheet.merge_range("K19:K20", "Сума,", styles["table_header"])
        sheet.merge_range("L19:L20", "Інвентарний номер",
                          styles["table_header"])
        sheet.merge_range("M19:M20", "Номер паспорта", styles["table_header"])
        sheet.merge_range("N19:N20",
                          "Порядковий номер запису за складською картотекою",
                          styles["table_header"])
        for indx, letter in enumerate(self.get_list_letters(1, 13), start=1):
            sheet.write(f"{letter}21", indx, styles["table_header"])

    @api.model
    def set_operations(self, workbook, sheet, styles, obj):
        cell_num = 21
        final_amount = 0
        for tmc_line in obj.work_order_tmc_line_ids:
            cell_num += 1
            product_name = self.get_param_or_empty(tmc_line.product_id.name)
            product_code = self.get_param_or_empty(
                tmc_line.product_id.default_code
            )
            product_uom = self.get_param_or_empty(tmc_line.product_uom.name)
            product_quantity = self.get_param_or_empty(tmc_line.quantity)
            final_amount += tmc_line.quantity
            sheet.write(f"D{cell_num}", product_name,
                        styles["table_content_left_calibri"])
            sheet.write(f"E{cell_num}", product_code,
                        styles["table_content_center_arial_small"])
            sheet.write(f"G{cell_num}", product_uom,
                        styles["table_content_left_arial_small"])
            sheet.write(f"H{cell_num}", product_quantity,
                        styles["table_content_right_arial_small"])
            sheet.write(f"I{cell_num}", product_quantity,
                        styles["table_content_right_arial_small"])

            sheet.write(f"B{cell_num}", "",
                        styles["table_content_right_arial_small"])
            sheet.write(f"C{cell_num}", "",
                        styles["table_content_left_calibri"])
            sheet.write(f"F{cell_num}", "",
                        styles["table_content_center_arial_small"])
            sheet.write(f"J{cell_num}", "", styles["table_content_right"])
            sheet.write(f"K{cell_num}", "", styles["table_content_right"])
            sheet.write(f"L{cell_num}", "", styles["table_content_left"])
            sheet.write(f"M{cell_num}", "", styles["table_content_left"])
            sheet.write(f"N{cell_num}", "", styles["table_content_left"])
        return cell_num, final_amount

    @api.model
    def set_footer(
        self, workbook, sheet, styles, obj, cell_num, quantity_summ
    ):
        cell_num = self.add_cell_space(cell_num)
        quantity_string = self.get_num_to_words_repr(
            int(quantity_summ), to='cardinal',
        ).capitalize()
        price_string = self.get_num_to_words_repr(0).capitalize()
        sheet.write(f"B{cell_num}", "Всього відпущено",
                    styles["left_top_arial_content_nine"])
        sheet.write(f"G{cell_num}", "найменувань, на суму ",
                    styles["left_top_arial_content_nine"])
        sheet.merge_range(f"D{cell_num}:F{cell_num}", quantity_string,
                          styles["left_top_nine_border_bottom"])
        sheet.merge_range(f"I{cell_num}:N{cell_num}", price_string,
                          styles["left_top_nine_border_bottom"])

        cell_num = self.add_cell_space(cell_num, 1)
        sheet.merge_range(f"D{cell_num}:F{cell_num}", "(прописом)",
                          styles["center_top"])
        sheet.merge_range(f"I{cell_num}:N{cell_num}", "(прописом)",
                          styles["center_top"])

        cell_num = self.add_cell_space(cell_num, 1)
        sheet.write(f"B{cell_num}", "Відпуск дозволив",
                    styles["left_top_arial_content_nine"])
        sheet.write(f"G{cell_num}", "Головний бухгалтер ",
                    styles["left_top_arial_content_nine"])
        sheet.merge_range(f"D{cell_num}:F{cell_num}", "",
                          styles["left_top_nine_border_bottom"])
        sheet.merge_range(f"I{cell_num}:N{cell_num}", "",
                          styles["left_top_nine_border_bottom"])

        cell_num = self.add_cell_space(cell_num)
        sheet.write(f"B{cell_num}", "Здав(відпустив)",
                    styles["left_top_arial_content_nine"])
        sheet.write(f"G{cell_num}", "Прийняв (одержав)",
                    styles["left_top_arial_content_nine"])
        sheet.merge_range(f"D{cell_num}:F{cell_num}", "",
                          styles["left_top_nine_border_bottom"])
        sheet.merge_range(f"I{cell_num}:N{cell_num}", "",
                          styles["left_top_nine_border_bottom"])

    @api.model
    def get_worksheet_name(self):
        return "Вимога на відпуск ТМЦ"

    def generate_xlsx_report(self, workbook, data, objs):
        styles = self.set_styles(workbook)
        for obj in objs:
            sheet_name = self.get_worksheet_name()
            sheet = workbook.add_worksheet(sheet_name)
            self.set_column_width(sheet)
            self.set_row_height(workbook, sheet)
            self.set_header(workbook, sheet, styles, obj)
            self.set_operation_headers(workbook, sheet, styles, obj)
            last_used_cell_num, quantity_summ = self.set_operations(
                workbook, sheet, styles, obj
            )
            self.set_footer(
                workbook, sheet, styles, obj, last_used_cell_num, quantity_summ
            )
