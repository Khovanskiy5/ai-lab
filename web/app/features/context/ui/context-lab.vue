<script setup lang="ts">
import { computed, ref, shallowRef, watch } from "vue";

import type { PanelEvents, PanelProps } from "../../../contracts/workspace";
import {
    type Detail,
    type Direction,
    type Patch,
    type Paths,
    response,
    type Selection,
    type Tab,
} from "../model/context";
import { experiment, matches, modified, options } from "../model/experiment";
import ContextForm from "./context-form.vue";
import ContextPaths from "./context-paths.vue";
import DirectionReport from "./direction-report.vue";
import PairBaseline from "./pair-baseline.vue";
import PatchReport from "./patch-report.vue";

const { signal = null, ...status } = defineProps<PanelProps>();
const emit = defineEmits<PanelEvents>();

const tab = ref<Tab>("context");
const form = ref(experiment());
const paths = shallowRef<Paths>();
const direction = shallowRef<Direction>();
const map = shallowRef<Patch>();
const detail = shallowRef<Detail>();
const step = ref(0);

const selection = ref<Selection>({ layer: 1, position: 1 });
const available = computed(() => status.active && status.ready && !status.pending);
const comparison = computed(() => {
    if (tab.value === "context") {
        return paths.value;
    }
    return tab.value === "patch" ? map.value : undefined;
});
const dirty = computed(() =>
    modified(tab.value === "direction" ? direction.value : comparison.value, form.value),
);
function calculate(): void {
    if (available.value) {
        emit("request", options(tab.value, form.value));
    }
}
function inspect(): void {
    if (!available.value || map.value === undefined || dirty.value) {
        return;
    }
    const { a, b } = map.value;
    emit("request", { operation: "detail", a, b, ...selection.value });
}
function reset(result: Patch): void {
    map.value = result;
    detail.value = undefined;
    selection.value = { layer: result.rows[0]?.layer ?? 1, position: result.tokens_b.length };
}
function accept(result: unknown): void {
    if (!response(result)) {
        return;
    }
    switch (result.operation) {
        case "context":
            paths.value = result;
            step.value = result.steps.length - 1;
            break;
        case "direction":
            direction.value = result;
            break;
        case "patch":
            reset(result);
            break;
        case "detail":
            if (map.value !== undefined && matches(map.value, result)) {
                detail.value = result;
            }
    }
}
watch(() => signal, accept, { immediate: true });
</script>

<template>
    <div class="context-lab">
        <section>
            <ContextForm
                v-model="form"
                v-model:tab="tab"
                :available="available"
                :dirty="dirty"
                @calculate="calculate"
            />
        </section>
        <PairBaseline
            v-if="comparison"
            :comparison="comparison"
            :class="{ updating: status.pending }"
        />
        <ContextPaths
            v-if="tab === 'context' && paths"
            v-model="step"
            :paths="paths"
            :class="{ updating: status.pending }"
        />
        <section v-if="tab === 'direction' && direction" :class="{ updating: status.pending }">
            <DirectionReport :direction="direction" />
        </section>
        <PatchReport
            v-if="tab === 'patch' && map"
            v-model="selection"
            :map="map"
            :detail="detail"
            :blocked="!available || dirty"
            :class="{ updating: status.pending }"
            @inspect="inspect"
        />
    </div>
</template>

<style scoped>
.updating {
    opacity: 0.72;
}
</style>
