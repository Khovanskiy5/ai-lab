import { createApp, h } from "vue";

import { offline } from "./features/debugger/model/viewer";
import DemoWorkspace from "./features/demo/ui/demo-workspace.vue";
import "./styles/controls.css";
import "./styles/base.css";
import "./styles/debugger.css";

createApp({
    setup() {
        offline();
        return () => h(DemoWorkspace);
    },
}).mount("#trace-app");
