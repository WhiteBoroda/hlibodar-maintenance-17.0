from odoo import models, api

DATE_FORMAT = "%d.%m.%Y"


class RequestForWriteoffOfGoodsXlsx(models.AbstractModel):
    _name = "report.report_xlsx.request_for_writeoff_of_goods_xlsx"
    _inherit = "report.report_xlsx.request_for_release_of_goods_xlsx"
    _description = "Request for writeoff of goods XLSX Report"

    @api.model
    def get_operation_type(self):
        return "Списання"

    @api.model
    def get_worksheet_name(self):
        return "Документ списання ТМЦ"

    @api.model
    def set_operations(self, workbook, sheet, styles, obj):
        cell_num = 21
        final_amount = 0
        filtered_lines = obj.work_order_tmc_line_ids.filtered(
            lambda line: line.actual_used
        )
        for tmc_line in filtered_lines:
            cell_num += 1
            product_name = self.get_param_or_empty(tmc_line.product_id.name)
            product_code = self.get_param_or_empty(
                tmc_line.product_id.default_code
            )
            product_uom = self.get_param_or_empty(tmc_line.product_uom.name)
            product_quantity = self.get_param_or_empty(tmc_line.actual_used)
            final_amount += tmc_line.actual_used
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
