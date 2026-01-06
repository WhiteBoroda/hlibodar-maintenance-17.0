from odoo import models, api

DATE_FORMAT = "%d.%m.%Y"
DATETIME_FORMAT = "%d.%m.%Y %H:%M:%S"


class WorkOrderXlsx(models.AbstractModel):
    _name = "report.report_xlsx.work_order_xlsx"
    _inherit = "report.report_xlsx.abstract"
    _description = "Work Order XLSX Report"

    def set_header(self, workbook, sheet, styles, obj):
        company_name = self.get_param_or_empty(
            obj.company_maintenance_request_id.name
        )
        department_name = self.get_param_or_empty(obj.department_id.name)
        datetime = self.get_param_or_empty(
            obj.formed_datetime, "datetime", formating=DATETIME_FORMAT
        )
        sheet.merge_range("B1:C1", company_name)
        sheet.merge_range("B2:C2", department_name)
        sheet.merge_range("B4:H4", f"{obj.name} от {datetime}",
                          styles["bold_center"])

    @api.model
    def set_styles(self, workbook):
        # pylint: disable=W0612
        left_top_border = workbook.add_format({"bold": True, "border": 1, 'align': 'left', "valign": "top", 'text_wrap': True})  # noqa: F841,E501,W0612
        left_center_border = workbook.add_format({"bold": True, "border": 1, 'align': 'left', "valign": "vcenter", 'text_wrap': True})  # noqa: F841,E501
        left_center = workbook.add_format({'align': 'left', "valign": "vcenter"})  # noqa: F841,E501
        left_center_bold = workbook.add_format({"bold": True, 'align': 'left', "valign": "vcenter"})  # noqa: F841,E501
        bold_center = workbook.add_format({"bold": True, "valign": "center", 'text_wrap': True})  # noqa: F841,E501
        left_center_border_content = workbook.add_format({"border": 1, 'align': 'left', "valign": "vcenter", 'text_wrap': True})  # noqa: F841,E501
        right_center_border_content = workbook.add_format({"border": 1, 'align': 'right', "valign": "vcenter", 'text_wrap': True})  # noqa: F841,E501
        center_border = workbook.add_format({"border": 1, "align": "center", "valign": "center", 'text_wrap': True})  # noqa: F841,E501
        top_border_center = workbook.add_format({"top": 1, "align": "center", "valign": "center", 'text_wrap': True})  # noqa: F841,E501
        # pylint: enable=W0612

        styles = {
            "left_top_border": workbook.formats[2],
            "left_center_border": workbook.formats[3],
            "left_center": workbook.formats[4],
            "left_center_bold": workbook.formats[5],
            "bold_center": workbook.formats[6],
            "left_center_border_content": workbook.formats[7],
            "right_center_border_content": workbook.formats[8],
            "center_border": workbook.formats[9],
            "top_border_center": workbook.formats[10],
        }
        return styles

    @api.model
    def set_column_width(self, sheet):
        sheet.set_column("A:A", 2)
        sheet.set_column("B:B", 9.4)
        sheet.set_column("C:C", 25.2)
        sheet.set_column("D:D", 28.2)
        sheet.set_column("E:E", 11.8)
        sheet.set_column("F:F", 25.8)
        sheet.set_column("G:G", 7)
        sheet.set_column("H:H", 12.8)

    @api.model
    def set_row_height(self, workbook, sheet):
        sheet.set_row(0, 12.75, )
        sheet.set_row(1, 12.75, )
        sheet.set_row(2, 12.75, )
        sheet.set_row(3, 12.75)
        sheet.set_row(4, 10.5, )
        sheet.set_row(5, 11.25, )
        sheet.set_row(6, 24, )
        sheet.set_row(7, 36, )
        sheet.set_row(8, 10.5, )
        sheet.set_row(9, 10.5, )
        sheet.set_row(10, 12.75, )
        sheet.set_row(11, 12.75, )
        sheet.set_row(12, 10.5, )
        sheet.set_row(13, 12, )
        sheet.set_row(14, 10.5, )
        sheet.set_row(15, 10.5, )
        sheet.set_row(16, 12.75, )
        sheet.set_row(17, 10.5, )

    def set_info_part(self, workbook, sheet, styles, obj):
        employee_name = self.get_param_or_empty(obj.employee_id.name)
        equipment_name = self.get_param_or_empty(obj.equipment_id.name)
        technological_number = self.get_param_or_empty(
            obj.equipment_id.technological_number
        )

        sheet.merge_range(
            "B7:D7",
            (
                "Заходи безпеки виконані, персонал "
                "проінструктований, роботи дозволені"
            ),
            styles["left_top_border"])
        sheet.merge_range(
            "E7:H7",
            (
                "Роботи закінчені, робоче місце прибрано, "
                "персонал виведено"
            ),
            styles["left_top_border"])
        sheet.write("B8", "Початок робіт", styles["left_top_border"])
        sheet.write("C8", "Відповідальний виконавець робіт, ПІП",
                    styles["left_top_border"])
        sheet.write("D8", "Допускаючий до робіт, ПІП",
                    styles["left_top_border"])
        sheet.write("E8", "Закінчення робіт", styles["left_top_border"])
        sheet.write("F8", "Відповідальний виконавець робіт, ПІП",
                    styles["left_top_border"])
        sheet.merge_range("G8:H8", "Допускаючий до робіт, ПІП",
                          styles["left_top_border"])

        sheet.write(
            "B9",
            self.get_param_or_empty(
                obj.formed_datetime, "date", formating=DATE_FORMAT
            ),
            styles["left_center_border"]
        )
        sheet.write("C9", employee_name, styles["left_center_border"])
        sheet.write("D9", employee_name, styles["left_center_border"])
        sheet.write(
            "E9",
            self.get_param_or_empty(
                obj.done_datetime, "date", formating=DATE_FORMAT
            ),
            styles["left_center_border"]
        )
        sheet.write("F9", employee_name, styles["left_center_border"])
        sheet.merge_range("G9:H9", employee_name, styles["left_center_border"])

        sheet.merge_range(
            "B11:H11",
            f"ОБ'ЄКТ РЕМОНТУ: {equipment_name} інв {technological_number}",
            styles["left_center_bold"]
        )

    @api.model
    def set_employee(self, workbook, sheet, styles, obj):
        cell_num = 14
        employees_names = (
            obj.work_order_operation_line_ids.mapped("employee_id.name")
            or ["-"]
        )

        sheet.write("B12", "ВИКОНАВЦІ РЕМОНТНИХ РОБІТ",
                    styles["left_center_bold"])
        sheet.merge_range("B14:H14", "Виконавець, ПІІП",
                          styles["left_center_border"])
        for employee_name in employees_names:
            cell_num = self.add_cell_space(cell_num, 1)
            cell_range = f"B{cell_num}:H{cell_num}"
            sheet.merge_range(cell_range, employee_name,
                              styles["left_center_border_content"])
        return cell_num

    @api.model
    def set_operations(self, workbook, sheet, styles, obj, cell_num):
        # amount = 1
        operations = obj.work_order_operation_line_ids

        cell_num = self.add_cell_space(cell_num)
        sheet.write(f"B{cell_num}", "ПЕРЕЛІК РОБІТ",
                    styles["left_center_bold"])
        cell_num = self.add_cell_space(cell_num)
        sheet.write(f"B{cell_num}", "№", styles["left_center_border"])
        sheet.merge_range(f"C{cell_num}:G{cell_num}", "Робота",
                          styles["left_center_border"])
        sheet.write(f"H{cell_num}", "Норма часу", styles["left_center_border"])
        if not operations:
            cell_num = self.add_cell_space(cell_num, 1)
            sheet.write(f"B{cell_num}", "-",
                        styles["right_center_border_content"])
            sheet.merge_range(f"C{cell_num}:G{cell_num}", "-",
                              styles["left_center_border_content"])
            sheet.write(f"H{cell_num}", "-", styles["center_border"])
        for index, operation in enumerate(operations, start=1):
            cell_num = self.add_cell_space(cell_num, 1)
            name = self.get_param_or_empty(operation.operation_id.name)
            duration = self.get_param_or_empty(operation.operation_id.duration)
            sheet.write(f"B{cell_num}", index,
                        styles["right_center_border_content"])
            sheet.merge_range(f"C{cell_num}:G{cell_num}", name,
                              styles["left_center_border_content"])
            sheet.write(f"H{cell_num}", duration, styles["center_border"])
        return cell_num

    @api.model
    def set_footer(self, workbook, sheet, styles, obj, cell_num):
        cell_num = self.add_cell_space(cell_num)
        sheet.merge_range(
            f"B{cell_num}:H{cell_num}",
            (
                "Робота повністю закінчена, інструменти та пристрої прибрані, "
                "персонал виведений"
            ),
            styles["left_center"]
        )

        cell_num = self.add_cell_space(cell_num)
        sheet.write(
            f"B{cell_num}",
            (
                "Наряд-допуск закритий о ________________ год. "
                "\"___\"________  20__ р."
            ),
            styles["left_center"]
        )

        cell_num = self.add_cell_space(cell_num)
        sheet.merge_range(f"B{cell_num}:C{cell_num}",
                          "Відповідальний керівник робіт",
                          styles["left_center"])
        cell_num = self.add_cell_space(cell_num, 1)
        sheet.merge_range(f"D{cell_num}:E{cell_num}",
                          "(підпис)",
                          styles["top_border_center"])

        cell_num = self.add_cell_space(cell_num)
        sheet.merge_range(f"B{cell_num}:C{cell_num}",
                          "Відповідальний виконавець робіт",
                          styles["left_center"])
        cell_num = self.add_cell_space(cell_num, 1)
        sheet.merge_range(f"D{cell_num}:E{cell_num}",
                          "(підпис)",
                          styles["top_border_center"])

    def generate_xlsx_report(self, workbook, data, objs):
        styles = self.set_styles(workbook)
        for obj in objs:
            sheet = workbook.add_worksheet("Наряд на виконання робіт")
            self.set_column_width(sheet)
            self.set_row_height(workbook, sheet)
            self.set_header(workbook, sheet, styles, obj)
            self.set_info_part(workbook, sheet, styles, obj)
            last_used_cell_num = self.set_employee(
                workbook, sheet, styles, obj
            )
            last_used_cell_num = self.set_operations(
                workbook, sheet, styles, obj, last_used_cell_num
            )
            self.set_footer(workbook, sheet, styles, obj, last_used_cell_num)
