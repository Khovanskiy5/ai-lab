<script setup lang="ts">
import { offline } from "./features/debugger/model/viewer";
import DemoPage from "./features/demo/ui/demo-page.vue";

offline();
</script>
<template>
    <DemoPage />
</template>
