from odoo import models, api, fields

DATE_FORMAT = "%d.%m.%Y"
DATETIME_FORMAT = "%d.%m.%Y %H:%M:%S"


class WorkCompletionXlsx(models.AbstractModel):
    _name = "report.report_xlsx.work_completion_xlsx"
    _inherit = "report.report_xlsx.abstract"
    _description = "Work Completion XLSX Report"

    def set_header(self, workbook, sheet, styles, obj):
        work_order_number = self.get_param_or_empty(obj.work_order_number)
        today = self.get_param_or_empty(
            fields.Datetime.now(), "date", formating=DATE_FORMAT
        )
        formed_date = self.get_param_or_empty(
            obj.formed_datetime, "date", formating=DATETIME_FORMAT
        )
        done_date = self.get_param_or_empty(
            obj.done_datetime, "date", formating=DATE_FORMAT
        )
        performer = self.get_param_or_empty(
            obj.contractor_id.name or obj.department_id.name
        )
        customer = self.get_param_or_empty(obj.equipment_id.department_id.name)
        equipment = self.get_param_or_empty(obj.equipment_id.name)
        technological_number = self.get_param_or_empty(
            obj.equipment_id.technological_number
        )

        sheet.merge_range("B3:F3", "АКТ", styles["bold_center"])
        sheet.merge_range("B4:F4", "ПРИЙНЯТТЯ ВИКОНАНИХ РОБІТ",
                          styles["bold_center"])

        sheet.merge_range("G3:G4", "Номер документа", styles["center_border"])
        sheet.merge_range("H3:H4", "Дата складання", styles["center_border"])
        sheet.merge_range("I3:M3", "Звітний період", styles["center_border"])
        sheet.merge_range("I4:K4", "З", styles["center_border"])
        sheet.merge_range("L4:M4", "До", styles["center_border"])

        sheet.write("G5", work_order_number, styles["center_border"])
        sheet.write("H5", today, styles["center_border"])
        sheet.merge_range("I5:K5", formed_date, styles["center_border"])
        sheet.merge_range("L5:M5", done_date, styles["center_border"])

        sheet.merge_range("B7:C7", "Виконавець:", styles["left_bold"])
        sheet.merge_range("B8:C8", "Замовник:", styles["left_bold"])
        sheet.merge_range("B9:C9", "Об'єкт ремонту:", styles["left_bold"])

        sheet.merge_range("D7:F7", performer)
        sheet.merge_range("D8:F8", customer)
        sheet.merge_range("D9:F9", f"{equipment} інв{technological_number}")

    @api.model
    def set_styles(self, workbook):
        # pylint: disable=R0914
        workbook.formats[0].set_font_size(10)

        # pylint: disable=W0612
        bold_center = workbook.add_format({"bold": True, "valign": "center", 'text_wrap': True, 'font_name': 'Arial', 'font_size': 12})  # noqa: F841,E501
        left_center_border_content = workbook.add_format({"border": 1, 'align': 'left', "valign": "vcenter", 'text_wrap': True, 'font_size': 10})  # noqa: F841,E501
        right_center_border_content = workbook.add_format({"border": 1, 'align': 'right', "valign": "vcenter", 'text_wrap': True, 'font_size': 10})  # noqa: F841,E501
        center_border = workbook.add_format({"border": 1, "align": "center", "valign": "vcenter", 'text_wrap': True, 'font_size': 10})  # noqa: F841,E501
        left_bold = workbook.add_format({"bold": True, 'align': 'left', 'text_wrap': True, 'font_name': 'Arial', 'font_size': 8})  # noqa: F841,E501

        center_border_top_bottom = workbook.add_format({"bottom": 1, "top": 1, "align": "center", "valign": "vcenter", 'text_wrap': True, 'font_size': 10})  # noqa: F841,E501
        center_border_left_top_bottom = workbook.add_format({"left": 1, "bottom": 1, "top": 1, "align": "center", "valign": "vcenter", 'text_wrap': True, 'font_size': 10})  # noqa: F841,E501
        center_border_right_top_bottom = workbook.add_format({"right": 1, "bottom": 1, "top": 1, "align": "center", "valign": "vcenter", 'text_wrap': True, 'font_size': 10})  # noqa: F841,E501

        left_center_italic = workbook.add_format({"italic": True, 'align': 'left', "valign": "vcenter", 'text_wrap': True, 'font_name': 'Arial', 'font_size': 8})  # noqa: F841,E501
        right_center_normal = workbook.add_format({'align': 'right', "valign": "vcenter", 'text_wrap': True, 'font_size': 10})  # noqa: F841,E501
        left_center_normal = workbook.add_format({'align': 'left', "valign": "vcenter", 'text_wrap': True, 'font_size': 10})  # noqa: F841,E501

        top_border_center = workbook.add_format({"top": 1, "align": "center", "valign": "center", 'text_wrap': True, 'font_name': 'Arial', 'font_size': 6})  # noqa: F841,E501
        left_bottom_normal = workbook.add_format({'align': 'left', "valign": "bottom", 'text_wrap': True, 'font_size': 10})  # noqa: F841,E501
        # pylint: enable=W0612

        styles = {
            "bold_center": workbook.formats[2],
            "left_center_border_content": workbook.formats[3],
            "right_center_border_content": workbook.formats[4],
            "center_border": workbook.formats[5],
            "left_bold": workbook.formats[6],
            "center_border_top_bottom": workbook.formats[7],
            "center_border_left_top_bottom": workbook.formats[8],
            "center_border_right_top_bottom": workbook.formats[9],
            "left_center_italic": workbook.formats[10],
            "right_center_normal": workbook.formats[11],
            "left_center_normal": workbook.formats[12],
            "top_border_center": workbook.formats[13],
            "left_bottom_normal": workbook.formats[14],
        }
        return styles

    @api.model
    def set_column_width(self, sheet):
        sheet.set_column("A:A", 5.4)
        sheet.set_column("B:B", 7.8)
        sheet.set_column("C:C", 9.2)
        sheet.set_column("D:D", 9.4)
        sheet.set_column("E:E", 10.2)
        sheet.set_column("F:F", 16.8)
        sheet.set_column("G:G", 10.2)
        sheet.set_column("H:H", 14.2)
        sheet.set_column("I:I", 5)
        sheet.set_column("J:J", 5.2)
        sheet.set_column("K:K", 2.8)
        sheet.set_column("L:L", 6.4)
        sheet.set_column("M:M", 6.6)
        sheet.set_column("N:N", 7.4)

    @api.model
    def set_row_height(self, workbook, sheet):
        sheet.set_row(0, 11.25)
        sheet.set_row(1, 11.25)
        sheet.set_row(2, 15.75)
        sheet.set_row(3, 15.75)
        sheet.set_row(4, 10.5)
        sheet.set_row(5, 11.25)
        sheet.set_row(6, 10.5)
        sheet.set_row(7, 10.5)
        sheet.set_row(8, 10.5)
        sheet.set_row(9, 11.25)
        sheet.set_row(10, 10.5)

    @api.model
    def set_operations(self, workbook, sheet, styles, obj):
        amount = 1
        operation_names = obj.work_order_operation_line_ids.mapped(
            "operation_id.name"
        )
        sheet.merge_range("B11:B12", "Номер", styles["center_border"])
        sheet.merge_range("C11:G12", "Найменування робіт",
                          styles["center_border"])
        sheet.merge_range("H11:H12", "Одиниця виміру", styles["center_border"])
        sheet.merge_range("I11:J12", "Кількість", styles["center_border"])
        sheet.merge_range("K11:N12", "Коментар", styles["center_border"])
        cell_num = 12
        for index, operation_name in enumerate(operation_names, start=1):
            cell_num += 1
            sheet.write(f"B{cell_num}", index,
                        styles["right_center_border_content"])
            sheet.merge_range(f"C{cell_num}:G{cell_num}", operation_name,
                              styles["left_center_border_content"])
            sheet.write(f"H{cell_num}:H{cell_num}", "",
                        styles["center_border"])
            sheet.merge_range(f"I{cell_num}:J{cell_num}", amount,
                              styles["center_border"])
            sheet.merge_range(f"K{cell_num}:N{cell_num}", "",
                              styles["center_border"])
        return cell_num

    def set_work_order_tmc_line(self, workbook, sheet, styles, obj, cell_num):
        # amount = 1
        final_summ = 0.0
        header_cell_max = cell_num + 1
        sheet.merge_range(f"B{cell_num}:B{header_cell_max}", "Номер",
                          styles["center_border"])
        sheet.merge_range(f"C{cell_num}:G{header_cell_max}", "Найменування",
                          styles["center_border"])
        sheet.merge_range(f"H{cell_num}:H{header_cell_max}", "Код",
                          styles["center_border"])
        sheet.merge_range(f"I{cell_num}:J{header_cell_max}", "Одиниця виміру",
                          styles["center_border"])
        sheet.merge_range(f"K{cell_num}:L{header_cell_max}", "Кількість",
                          styles["center_border"])
        sheet.merge_range(f"M{cell_num}:N{header_cell_max}", "Вартість",
                          styles["center_border"])
        cell_num = header_cell_max
        for index, line in enumerate(obj.work_order_tmc_line_ids, start=1):
            cell_num += 1
            final_summ += line.real_cost
            sheet.write(f"B{cell_num}", index, styles["center_border"])
            sheet.merge_range(
                f"C{cell_num}:G{cell_num}",
                self.get_param_or_empty(line.product_id.name),
                styles["left_center_border_content"]
            )
            sheet.write(
                f"H{cell_num}",
                self.get_param_or_empty(line.product_id.default_code),
                styles["center_border"]
            )
            sheet.merge_range(
                f"I{cell_num}:J{cell_num}",
                self.get_param_or_empty(line.product_uom.name),
                styles["left_center_border_content"]
            )
            sheet.merge_range(
                f"K{cell_num}:L{cell_num}",
                self.get_param_or_empty(line.actual_used, default=0.0),
                styles["center_border"]
            )
            sheet.merge_range(
                f"M{cell_num}:N{cell_num}",
                self.get_param_or_empty(line.real_cost, default=0.0),
                styles["center_border"],
            )
        cell_num += 1
        sheet.write(f"I{cell_num}", "",
                    styles["center_border_left_top_bottom"])
        sheet.write(f"J{cell_num}", "", styles["center_border_top_bottom"])
        sheet.merge_range(f"K{cell_num}:L{cell_num}", "ВСЬОГО:",
                          styles["center_border_top_bottom"])
        sheet.merge_range(f"M{cell_num}:N{cell_num}", final_summ,
                          styles["center_border_right_top_bottom"])
        return cell_num, final_summ

    @api.model
    def set_worker_hours(self, workbook, sheet, styles, obj, cell_num):
        self.env.cr.execute("""
            SELECT he.name, SUM(COALESCE(wool.actual_time, 0))
              FROM work_order_operation_line wool
              JOIN hr_employee he ON wool.employee_id = he.id
             WHERE wool.work_order_id = ANY(%(work_order_ids)s)
             GROUP BY he.name
        """, {
            "work_order_ids": obj.ids
        },)

        results = self.env.cr.fetchall() or [("-", "-")]
        final_summ = 0.0
        header_cell_max = cell_num + 1
        sheet.merge_range(f"B{cell_num}:B{header_cell_max}", "Номер",
                          styles["center_border"])
        sheet.merge_range(f"C{cell_num}:F{header_cell_max}",
                          "ПІП співробітника", styles["center_border"])
        sheet.merge_range(f"G{cell_num}:I{header_cell_max}", "Кваліфікація",
                          styles["center_border"])
        sheet.merge_range(f"J{cell_num}:L{header_cell_max}",
                          "Час роботи (годин)", styles["center_border"])
        sheet.merge_range(f"M{cell_num}:N{header_cell_max}", "Вартість",
                          styles["center_border"])
        cell_num = header_cell_max
        for index, line in enumerate(results, start=1):
            cell_num += 1
            name = line[0] or "-"
            hours = line[1]
            cost = 0.0
            final_summ += cost
            sheet.write(f"B{cell_num}", index, styles["center_border"])
            sheet.merge_range(f"C{cell_num}:F{cell_num}", name,
                              styles["left_center_border_content"])
            sheet.merge_range(f"G{cell_num}:I{cell_num}", "",
                              styles["center_border"])
            sheet.merge_range(f"J{cell_num}:L{cell_num}", hours,
                              styles["left_center_border_content"])
            sheet.merge_range(f"M{cell_num}:N{cell_num}", cost,
                              styles["center_border"])
        cell_num += 1
        sheet.merge_range(f"J{cell_num}:L{cell_num}", "ВСЬОГО:",
                          styles["center_border_left_top_bottom"])
        sheet.merge_range(f"M{cell_num}:N{cell_num}", final_summ,
                          styles["center_border_right_top_bottom"])
        return cell_num, final_summ

    def set_total(
        self, workbook, sheet, styles, obj, cell_num, operation_lines_summ,
        hours_summ
    ):
        cell_num = self.add_cell_space(cell_num)
        total_summ = operation_lines_summ + hours_summ
        sum_in_words = self.get_num_to_words_repr(total_summ).capitalize()

        sheet.merge_range(
            f"B{cell_num}:D{cell_num}", "Усього надано послуг на суму:",
            styles["left_center_italic"]
        )
        sheet.write(f"E{cell_num}", total_summ, styles["right_center_normal"])
        sheet.merge_range(
            f"F{cell_num}:M{cell_num}", f"гривень ({sum_in_words})",
            styles["left_center_normal"]
        )
        return cell_num

    @api.model
    def set_footer(self, workbook, sheet, styles, obj, cell_num):
        cell_num = self.add_cell_space(cell_num, 1)
        sheet.merge_range(f"B{cell_num}:M{cell_num}",
                          "Перераховані вище послуги виконані повністю "
                          "і в строк. Замовник претензій щодо обсягу, якості "
                          "та термінів надання послуг не має.",
                          styles["left_bottom_normal"])
        sheet.set_row(cell_num - 1, 21.75)

        cell_num = self.add_cell_space(cell_num, 1)
        sheet.merge_range(f"B{cell_num}:D{cell_num}",
                          "Представник замовника",
                          styles["left_bold"])
        sheet.merge_range(f"G{cell_num}:K{cell_num}",
                          "Представник виконавця",
                          styles["left_bold"])

        cell_num = self.add_cell_space(cell_num)
        sheet.merge_range(f"E{cell_num}:F{cell_num}",
                          "(підпис)",
                          styles["top_border_center"])
        sheet.merge_range(f"I{cell_num}:M{cell_num}",
                          "(підпис)",
                          styles["top_border_center"])

    def set_separator_string(
        self, workbook, sheet, styles, string, last_used_cell_num,
        style="left_bold"
    ):
        last_used_cell_num = self.add_cell_space(last_used_cell_num)
        sheet.merge_range(f"B{last_used_cell_num}:M{last_used_cell_num}",
                          string,
                          styles[style])
        last_used_cell_num = self.add_cell_space(last_used_cell_num)
        return last_used_cell_num

    def generate_xlsx_report(self, workbook, data, objs):
        styles = self.set_styles(workbook)
        for obj in objs:
            sheet = workbook.add_worksheet("Акт виконаних робіт")
            self.set_column_width(sheet)
            self.set_row_height(workbook, sheet)
            self.set_header(workbook, sheet, styles, obj)
            last_used_cell_num = self.set_operations(
                workbook, sheet, styles, obj
            )
            last_used_cell_num = self.set_separator_string(
                workbook, sheet, styles,
                "Використані такі матеріали та комплектуючі:",
                last_used_cell_num
            )
            last_used_cell_num, operation_lines_summ = (
                self.set_work_order_tmc_line(
                    workbook, sheet, styles, obj, last_used_cell_num
                )
            )
            last_used_cell_num = self.set_separator_string(
                workbook, sheet, styles,
                "Для виконання робіт було залучено:", last_used_cell_num
            )
            last_used_cell_num, hours_summ = self.set_worker_hours(
                workbook, sheet, styles, obj, last_used_cell_num
            )
            last_used_cell_num = self.set_total(
                workbook, sheet, styles, obj, last_used_cell_num,
                operation_lines_summ, hours_summ
            )
            self.set_footer(workbook, sheet, styles, obj, last_used_cell_num)
