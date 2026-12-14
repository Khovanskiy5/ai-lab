<script setup lang="ts">
import { computed, reactive, ref, shallowReactive, watch } from "vue";

import type { PanelEvents, PanelProps } from "../../../contracts/workspace";
import { type Gradient, type Measure, type Mode, response, type Trial } from "../model/attribution";
import { experiment, options } from "../model/experiment";
import AtlasReport from "./atlas-report.vue";
import ContributionBars from "./contribution-bars.vue";
import EncoderReport from "./encoder-report.vue";
import FeatureForm from "./feature-form.vue";
import GradientReport from "./gradient-report.vue";
import NeuronMicroscope from "./neuron-microscope.vue";
import TrialExamples from "./trial-examples.vue";
import TrialReport from "./trial-report.vue";

const { signal = null, ...status } = defineProps<PanelProps>();
const emit = defineEmits<PanelEvents>();

const form = ref(experiment());
const measure = ref<Measure>("product");
const order = ref("high");
const available = computed(() => status.active && status.ready && !status.pending);
const parameters = computed(() => options(form.value));
// Ответ может прийти уже после перехода в соседний опыт.
const results = shallowReactive<Partial<Record<Mode, Gradient | Trial>>>({});
const snapshots = reactive<Partial<Record<Mode, string>>>({});
let sent = "";
function calculate(): void {
    if (!available.value) {
        return;
    }
    sent = JSON.stringify(parameters.value);
    emit("request", parameters.value);
}

watch(
    () => signal,
    (value) => {
        if (!response(value)) {
            return;
        }
        results[value.operation] = value;
        snapshots[value.operation] = sent;
        if (value.operation === "gradient" && !value.integrated && measure.value === "integrated") {
            measure.value = "product";
        }
    },
    { immediate: true },
);
const result = computed(() => results[form.value.mode]);
const dirty = computed(
    () =>
        result.value !== undefined &&
        snapshots[form.value.mode] !== JSON.stringify(parameters.value),
);
function openAtlas(index: number): void {
    form.value.neuron = index;
    form.value.feature = "";
    form.value.mode = "atlas";
}
function select(index: number): void {
    if (form.value.mode !== "neuron") {
        form.value.feature = index;
    } else {
        form.value.neuron = index;
    }
    calculate();
}
</script>

<template>
    <div class="feature_lab">
        <FeatureForm v-model="form" :available="available" :dirty="dirty" @calculate="calculate" />
        <section v-if="result">
            <h3>
                Цель для «{{ result.prompt }}»: <code>{{ result.target }}</code> (ID
                {{ result.target_id }})
            </h3>
            <p v-if="result.candidate.length > 1">
                Проверяем первый токен из {{ result.candidate.join(" · ") }}.
            </p>
            <p v-else-if="!result.candidate.length">Цель — лидер исходного прогноза.</p>
            <GradientReport v-if="result.operation === 'gradient'" :gradient="result" />
            <TrialReport v-else :trial="result" />
        </section>
        <NeuronMicroscope
            v-if="result?.operation === 'neuron' && result.microscope"
            :trial="result"
            :probe="result.microscope"
            :blocked="!available || dirty"
            @atlas="openAtlas"
            @choose="select"
        />
        <AtlasReport
            v-if="result?.operation === 'atlas' && result.atlas"
            :atlas="result.atlas"
            :trial="result"
            :blocked="!available || dirty"
            @choose="select"
        />
        <EncoderReport
            v-if="result && result.operation !== 'gradient' && result.sae"
            :sae="result.sae"
        />
        <ContributionBars v-if="result" v-model="measure" :result="result" />
        <section v-if="result && result.operation !== 'gradient'">
            <TrialExamples
                v-model="order"
                :trial="result"
                :blocked="!available || dirty"
                @choose="select"
            />
        </section>
    </div>
</template>
