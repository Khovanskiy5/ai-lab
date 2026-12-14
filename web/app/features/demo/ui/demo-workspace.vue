<script setup lang="ts">
import { ref, watch } from "vue";

import { resolve, screens } from "../../../contracts/workspace";
import { viewer } from "../../debugger/model/viewer";
import LearningDemo from "../../training/ui/learning-demo.vue";
import GlossaryPage from "../../tutorial/ui/glossary-page.vue";
import HelpOverlay from "../../tutorial/ui/help-overlay.vue";
import DemoTrace from "./demo-trace.vue";

const { mode } = viewer();
const graph = resolve("network");
const grid = resolve("grid");
const learning = resolve("learning");
const glossary = resolve("glossary");
const pages = [graph, grid, learning, glossary];
const origin = ref(graph);
const url = new URL(location.href);
const requested = resolve(url.searchParams.get("lesson"));
mode.value = pages.includes(requested) ? requested : graph;
watch(mode, (next, previous) => {
    if (next === glossary) {
        origin.value = previous;
    }
    const address = new URL(location.href);
    address.searchParams.set("lesson", screens[next]?.slug ?? "network");
    address.searchParams.delete("term");
    history.replaceState(history.state, "", address);
});
function back(): void {
    mode.value = origin.value;
}
</script>
<template>
    <HelpOverlay />
    <nav class="row links" aria-label="Разделы демонстрации">
        <button
            v-for="page in pages"
            :key="page"
            type="button"
            :aria-pressed="mode === page"
            @click="() => (mode = page)"
        >
            {{ screens[page]?.title }}
        </button>
    </nav>
    <GlossaryPage v-if="mode === glossary" :origin="origin" @back="back" />
    <section v-if="mode === learning"><LearningDemo /></section>
    <DemoTrace v-if="mode === graph || mode === grid" />
</template>
<style scoped>
nav {
    column-gap: 1.25rem;
    border-block: 1px solid var(--color-edge);
    padding-block: 0.375rem;
}
</style>
