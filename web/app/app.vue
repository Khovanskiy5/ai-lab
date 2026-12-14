<script setup lang="ts">
import DemoRoot from "./demo-root.vue";
import { install } from "./features/debugger/model/session";
import DeskFrame from "./features/workbench/ui/desk-frame.vue";

const isDemo = import.meta.env.VITE_TRACE_DEMO === "1";
const Surface = isDemo ? DemoRoot : DeskFrame;
if (!isDemo) {
    install();
}
</script>
<template>
    <Surface />
</template>
