<script setup lang="ts">
import { ref, watch } from "vue";

import { studies, type Study, type StudyRequest } from "../contracts/workspace";
import FeatureLab from "../features/attribution/ui/feature-lab.vue";
import CircuitLab from "../features/circuits/ui/circuit-lab.vue";
import ContextLab from "../features/context/ui/context-lab.vue";
import FactsLab from "../features/facts/ui/facts-lab.vue";
import GenerationLab from "../features/generation/ui/generation-lab.vue";
import ProfileLab from "../features/profiling/ui/profile-lab.vue";
import BuilderLab from "../features/training/ui/builder/builder-lab.vue";

const { current, status, results } = defineProps<{
    /** Видимый опыт или другой раздел приложения. */
    current: Study | undefined;
    /** Доступность сервера и состояние общего расчёта. */
    status: { ready: boolean; pending: boolean };
    /** Последний ответ каждого опыта в этом подключении. */
    results: Partial<Record<Study, unknown>>;
}>();
const emit = defineEmits<{ request: [request: StudyRequest] }>();
const panels = {
    builder: BuilderLab,
    circuits: CircuitLab,
    context: ContextLab,
    features: FeatureLab,
    facts: FactsLab,
    profiling: ProfileLab,
    generation: GenerationLab,
};
// Скрытые панели продолжают получать результаты уже отправленных запросов.
const opened = ref(new Set<Study>());
watch(
    () => current,
    (name) => {
        if (name) {
            opened.value.add(name);
        }
    },
    { immediate: true },
);
function request(name: Study, options: Record<string, unknown>): void {
    if (status.ready && current === name) {
        emit("request", { kind: "study", name, options });
    }
}
</script>
<template>
    <template v-for="key in studies" :key="key">
        <div v-if="opened.has(key)" :hidden="current !== key">
            <component
                :is="panels[key]"
                :active="current === key"
                :ready="current === key && status.ready"
                :pending="status.pending"
                :signal="results[key]"
                @request="(options: Record<string, unknown>) => request(key, options)"
            />
        </div>
    </template>
</template>
