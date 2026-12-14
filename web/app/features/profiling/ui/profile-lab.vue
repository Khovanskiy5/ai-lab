<script setup lang="ts">
import { computed, ref } from "vue";

import type { PanelEvents, PanelProps } from "../../../contracts/workspace";
import { session } from "../../debugger/model/session";
import TermHint from "../../tutorial/ui/term-hint.vue";
import { profile } from "../model/results";
import ProfileReport from "./profile-report.vue";

const { ready: isReady, pending: isPending, active: isActive, signal } = defineProps<PanelProps>();
const emit = defineEmits<PanelEvents>();
const { layer_count: layers, run, prompt } = session();
const phrase = ref(run.value?.prompt ?? prompt.value);
const layer = ref(1);
const report = computed(() => (profile(signal) ? signal : undefined));
const canMeasure = computed(
    () => isReady && isActive && !isPending && Boolean(phrase.value.trim()),
);
function launch(): void {
    if (canMeasure.value) {
        emit("request", { prompt: phrase.value, layer: layer.value });
    }
}
</script>
<template>
    <section>
        <h2>Сколько времени и памяти нужно модели? <TermHint name="cpu" /></h2>
        <p>
            Измерим время каждого слоя на процессоре и объём числовых данных. На выбранном слое
            сравним, как округление чисел меняет результат одной операции. До 64 токенов.
            <TermHint name="precision" />
        </p>
        <label>Фраза<textarea v-model="phrase" maxlength="400" /></label>
        <div class="row">
            <label>
                Слой для сравнения точности
                <select v-model="layer">
                    <option v-for="i in layers" :key="i" :value="i">{{ i }}</option>
                </select>
            </label>
            <button type="button" class="primary" :disabled="!canMeasure" @click="launch">
                Измерить на CPU
            </button>
            <span role="status">{{ isPending ? "Идёт расчёт…" : "" }}</span>
        </div>
    </section>
    <section v-if="report">
        <ProfileReport :data="report" />
    </section>
</template>
