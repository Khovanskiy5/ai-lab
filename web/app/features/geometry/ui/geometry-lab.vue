<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, shallowRef, useTemplateRef, watch } from "vue";

import type {
    Arithmetic,
    GeometryRequest,
    GeometryResult,
    Steering,
    Trajectory,
} from "../../../contracts/geometry";
import TermHint from "../../tutorial/ui/term-hint.vue";
import { defaults, type Destination, direction, request, stale, type Tab } from "../model/requests";
import ArithmeticReport from "./arithmetic-report.vue";
import GeometryForm from "./geometry-form.vue";
import GeometryPath from "./geometry-path.vue";
import SteeringReport from "./steering-report.vue";

const { signal, ...status } = defineProps<{
    /** Лаборатория открыта. */
    active: boolean;
    /** Можно отправить запрос. */
    ready: boolean;
    /** На сервере идёт расчёт. */
    pending: boolean;
    /** Последний ответ сервера. */
    signal: GeometryResult | undefined;
    /** Число слоёв в модели. */
    count: number;
}>();
const emit = defineEmits<{ request: [request: GeometryRequest] }>();
const names = {
    path: "Путь по слоям",
    steer: "Управление направлением",
    math: "Арифметика векторов",
};
const panel = useTemplateRef<HTMLDivElement>("panel");
const tab = ref<Tab>("path");
const draft = ref(defaults());
const path = shallowRef<Trajectory>();
const steer = shallowRef<Steering>();
const math = shallowRef<Arithmetic>();
const results = { path, steer, math };
const version = ref(0);
const started = new Set<Tab>();
const wanted = computed(() => request(tab.value, draft.value));
const dirty = computed(() => stale(results[tab.value].value, wanted.value));
const delay = 160;
let timer: ReturnType<typeof setTimeout> | undefined;
const queued = ref(false);
function calculate(): void {
    clearTimeout(timer);
    if (!status.active || !status.ready) {
        return;
    }
    queued.value = false;
    started.add(tab.value);
    emit("request", wanted.value);
}
function schedule(): void {
    clearTimeout(timer);
    queued.value = true;
    timer = setTimeout(calculate, delay);
}
watch(
    () => signal,
    (result) => {
        if (result?.operation === "path") {
            path.value = result;
            version.value += 1;
        }
        if (result?.operation === "steer") {
            steer.value = result;
        }
        if (result?.operation === "math") {
            math.value = result;
        }
    },
);
watch(
    [() => status.active, tab, () => status.ready],
    () => {
        if (!status.active || tab.value !== "steer") {
            clearTimeout(timer);
            queued.value = false;
        }
        if (status.active && status.ready && (!started.has(tab.value) || queued.value)) {
            calculate();
        }
    },
    { immediate: true },
);
onBeforeUnmount(() => {
    clearTimeout(timer);
});
function redirect(destination: Destination): void {
    draft.value = direction(draft.value, destination);
    tab.value = "steer";
    queued.value = true;
    void nextTick().then(() => {
        panel.value?.scrollIntoView({ block: "start" });
    });
}
</script>

<template>
    <div ref="panel" class="geometry">
        <section>
            <nav class="row" aria-label="Геометрические опыты">
                <button
                    v-for="(name, key) in names"
                    :key="key"
                    type="button"
                    :aria-pressed="tab === key"
                    @click="() => (tab = key)"
                >
                    {{ name }}
                </button>
            </nav>
            <p v-if="tab === 'path'">
                Проследите, как меняется вектор последнего токена. Длина показывает размер вектора,
                угол — насколько он повернулся. 0° — то же направление, 90° — прямой угол, 180° —
                противоположное. <TermHint name="vector" />
            </p>
            <p v-else-if="tab === 'steer'">
                Добавим к последней позиции после выбранного слоя вектор вдоль выходного веса
                токена. Знак меняет направление, число задаёт процент от длины состояния. Остальные
                слои пересчитаются. Веса Qwen не меняются. <TermHint name="projection" />
            </p>
            <p v-else>
                Вычтите один вектор из другого и прибавьте третий. Какие токены окажутся ближе всего
                по направлению? Это опыт с входной таблицей, а не генерация текста.
                <TermHint name="projection" />
            </p>
            <GeometryForm
                v-model="draft"
                :tab="tab"
                :count="count"
                :ready="status.ready"
                @calculate="calculate"
                @schedule="schedule"
            />
            <p v-if="pending" role="status">Идёт расчёт…</p>
            <p v-else-if="dirty">Поля изменены. Ниже показан предыдущий расчёт.</p>
        </section>
        <section v-if="path" :hidden="tab !== 'path'">
            <GeometryPath
                :key="version"
                :data="path"
                :active="status.active && tab === 'path'"
                @steer="redirect"
            />
        </section>
        <section v-if="tab === 'steer' && steer"><SteeringReport :steering="steer" /></section>
        <div :hidden="tab !== 'math'"><ArithmeticReport v-if="math" :math="math" /></div>
    </div>
</template>

<style scoped>
.geometry :deep(.grid) {
    display: grid;
    grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
    align-items: center;
    gap: 1.375rem;
    margin-block-start: 0.75rem;
}

.geometry :deep(.scroll) {
    overflow: auto;
    max-block-size: 21.875rem;
}

.geometry :deep(table) {
    inline-size: 100%;
    text-align: end;
    font-size: 1rem;
    border-collapse: collapse;
}

.geometry :deep(:is(th, td)) {
    padding: 0.4375rem;
    border-block-end: 1px solid var(--color-edge);
    white-space: nowrap;
}

.geometry :deep(th:first-child) {
    text-align: start;
}

.geometry :deep(thead th) {
    position: sticky;
    inset-block-start: 0;
    background: var(--color-paper);
}

.geometry :deep(details) {
    margin-block-start: 0.625rem;
}

@media (max-width: 53.125rem) {
    .geometry :deep(.grid) {
        grid-template-columns: minmax(0, 1fr);
    }
}
</style>
