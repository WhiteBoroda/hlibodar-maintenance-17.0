/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { PivotRenderer } from "@web/views/pivot/pivot_renderer"

patch(PivotRenderer.prototype, {
    /**
     * Open view in a dialog in order to prevent pivot view from rerendering
     */
    openView(domain, views, context) {
        if (context['open_pivot_measure_in_new_window']) {
            this.actionService.doAction({
                type: "ir.actions.act_window",
                name: this.model.metaData.title,
                res_model: this.model.metaData.resModel,
                views: views,
                view_mode: "list",
                target: 'new',
                context,
                domain,
            })
        }
        else {
            super.openView(domain, views, context);
        }
    }
})
