<script setup lang="ts">
import { ref, watch } from "vue";

import { type Focus } from "../../debugger/model/attention";
import { viewer } from "../../debugger/model/viewer";
import AttentionGraph from "../../debugger/ui/inspector/attention-graph.vue";
import LayerView from "../../debugger/ui/inspector/layer-view.vue";

const focus = defineModel<Focus | undefined>();
const { frame, current, selected_layer: layer, layer_count: count } = viewer();
const graph = ref(false);
watch(focus, (node) => {
    graph.value = Boolean(node);
});
function summary(): void {
    focus.value = undefined;
    graph.value = false;
}
function attention(): void {
    graph.value = true;
}
function previous(): void {
    layer.value--;
}
function next(): void {
    layer.value++;
}
</script>
<template>
    <div class="row controls">
        <button type="button" :disabled="layer === 1" @click="previous">← Назад</button>
        <label
            >Слой {{ layer }} из {{ count }}
            <input v-model.number="layer" type="range" min="1" :max="count" />
        </label>
        <button type="button" :disabled="layer === count" @click="next">Далее →</button>
    </div>
    <div class="row links">
        <button type="button" :aria-pressed="!graph" @click="summary">Прогноз</button>
        <button type="button" :aria-pressed="graph" @click="attention">
            Связи токенов и голов
        </button>
    </div>
    <template v-if="frame && current">
        <AttentionGraph
            v-if="graph && frame.attention"
            v-model="focus"
            :layer="layer"
            :tokens="current.tokens"
            :rows="frame.attention"
            :masked="0"
            is-recording
        />
        <LayerView
            v-else
            :frame="frame"
            :pass="current"
            :masked="0"
            :index="layer"
            :count="count"
        />
    </template>
</template>
<style scoped>
.controls label {
    display: grid;
    text-align: center;
    flex: 1;
    min-inline-size: 5rem;
}
input {
    inline-size: 100%;
    margin: 0;
}
.links {
    gap: 1rem;
    margin-block: 0.75rem;
}
</style>
