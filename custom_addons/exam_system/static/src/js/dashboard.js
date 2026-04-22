/** @odoo-module **/
import { registry } from "@web/core/registry";
const { Component, onWillStart, useState } = owl;
import { useService } from "@web/core/utils/hooks";

class ExamDashboard extends Component {
    setup() {
        this.rpc = useService("rpc");
        this.action = useService("action");
        this.state = useState({
            data: {}
        });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        const result = await this.rpc("/exam/dashboard_data", {});
        this.state.data = result;
    }

    openAction(resModel, domain, name, viewMode = 'list') {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: name,
            res_model: resModel,
            domain: domain,
            views: viewMode === 'form' ? [[false, 'form']] : [[false, 'list'], [false, 'form']],
            target: 'current',
        });
    }
}
ExamDashboard.template = "exam_system.ExamDashboardMain";

registry.category("actions").add("exam_dashboard_tag", ExamDashboard);
