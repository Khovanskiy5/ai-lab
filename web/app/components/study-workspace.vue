<script setup lang="ts">
import { computed, useTemplateRef } from "vue";

import { resolve } from "../contracts/workspace";
import { session } from "../features/debugger/model/session";
import GeometryLab from "../features/geometry/ui/geometry-lab.vue";
import type { Observation } from "../features/parameters/model/experiment";
import ModelLab from "../features/parameters/ui/model-lab.vue";
import LearningDemo from "../features/training/ui/learning-demo.vue";
import StudyPanels from "./study-panels.vue";

const {
    study,
    connected,
    status,
    live_studies: studies,
    busy,
    lab_pending: waiting,
    lab_owner: owner,
    lab_error: failure,
    study_results: results,
    request,
    mode,
    live_geometry: geometry,
    geometry_signal: vectors,
    layer_count: layers,
    inventory,
    lab_signal: response,
    live_overfit: validation,
    head_count: heads,
    auto,
    prompt,
    limit,
    points,
    disabled_layer: disabled,
    patch_layer: patch,
    reference,
    watch_config: settings,
    start,
} = session();
const lab = useTemplateRef<{ train: () => void }>("lab");
function train(): void {
    lab.value?.train();
    mode.value = 4;
}
const LENGTH = 3;
function observe({ layer, neuron, text }: Observation): void {
    if (busy.value || waiting.value) {
        return;
    }
    auto.value = false;
    prompt.value = text;
    limit.value = LENGTH;
    points.value = [];
    disabled.value = 0;
    patch.value = 0;
    reference.value = undefined;
    settings.value = { layer, neuron, threshold: null };
    mode.value = 1;
    start();
}
const availability = computed(() => ({
    ready: connected.value && studies.value && !busy.value && !waiting.value,
    pending: waiting.value,
}));
const activity = computed(() => ({
    ready:
        mode.value === resolve("parameters") &&
        connected.value &&
        Boolean(inventory.value) &&
        !busy.value &&
        !waiting.value,
    busy: busy.value,
    pending: waiting.value,
    error: owner.value === "lab" ? failure.value : "",
}));
const limits = computed(() => ({ count: layers.value, heads: heads.value }));
</script>
<template>
    <div v-if="study">
        <p v-if="!connected" role="status">{{ status }}</p>
        <p v-else-if="!studies">
            Для новых опытов нужен обновлённый Python-сервер. Перезапустите start.command.
        </p>
        <p v-else-if="busy">Завершите или остановите текущий запуск отладчика.</p>
        <p v-else-if="waiting" role="status">Вычисления идут на этом компьютере…</p>
        <p v-else-if="owner === study && failure" role="alert">{{ failure }}</p>
    </div>
    <StudyPanels :current="study" :status="availability" :results="results" @request="request" />
    <div :hidden="mode !== 5">
        <p v-if="!connected" role="status">{{ status }}</p>
        <p v-else-if="busy">Завершите или остановите текущий запуск отладчика.</p>
        <p v-else-if="!geometry">Для геометрии перезапустите start.command.</p>
        <p v-if="owner === 'geometry' && failure" role="alert">{{ failure }}</p>
        <GeometryLab
            :active="mode === 5"
            :ready="connected && geometry && !busy && !waiting"
            :signal="vectors"
            :pending="waiting"
            :count="layers"
            @request="request"
        />
    </div>
    <div :hidden="mode !== 4">
        <p v-if="connected && !inventory">
            Для новых опытов перезапустите start.command. Для базовой отладки перезапуск не нужен.
        </p>
        <p v-if="!connected" role="status">
            Подключаемся к локальной модели… Если сервер не запущен, откройте start.command.
        </p>
        <ModelLab
            ref="lab"
            :signal="response"
            :inventory="inventory"
            :validation="validation"
            :status="activity"
            :limits="limits"
            @request="request"
            @observe="observe"
        />
        <p v-if="!connected">{{ status }}</p>
    </div>
    <section v-if="mode === 3">
        <LearningDemo />
        <button type="button" :disabled="waiting" @click="train">
            Параметры и опыты → Свой трансформер
        </button>
    </section>
</template>
