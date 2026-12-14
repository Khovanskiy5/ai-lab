<script setup lang="ts">
import { computed, ref, shallowRef, watch } from "vue";

import type { Run } from "../../../../contracts/trace";
import { resolve } from "../../../../contracts/workspace";
import {
    type Bookmark,
    capacity,
    checkpoint,
    interventions,
    timeline,
    title,
} from "../../model/history";
import { reason } from "../../model/replay";
import { session } from "../../model/session";
import BranchCompare from "./branch-compare.vue";

const { expanded: isExpanded } = defineProps<{
    /** В отдельной вкладке сразу показываем шкалу. */
    expanded: boolean;
}>();
const {
    run,
    mode,
    branch,
    paused,
    busy,
    connected,
    lab_pending: pending,
    replaying,
    inspect,
    selected_pass: offset,
    selected_layer: layer,
    initial,
} = session();
const preview = 40;
function label(item: Bookmark): string {
    const snippet = item.run.prompt.slice(0, preview);
    return `№ ${String(item.id)} · ${snippet} · шаг ${String(item.position + 1)}`;
}
const records = shallowRef<Bookmark[]>([]);
const chosen = ref(0);
const against = ref(0);
const cursor = ref<number>();
const saved = computed(() => records.value.find((item) => item.id === chosen.value));
const source = computed(() => saved.value?.run ?? run.value);
const comparison = computed(() =>
    saved.value ? run.value : records.value.find((item) => item.id === against.value)?.run,
);
const steps = computed(() => (source.value ? timeline(source.value) : []));
const last = computed(() => Math.max(0, steps.value.length - 1));
const live = computed(() =>
    steps.value.findLastIndex((item) => item.offset === offset.value && item.layer === layer.value),
);
const position = computed(() =>
    Math.min(
        cursor.value ?? saved.value?.position ?? (live.value < 0 ? last.value : live.value),
        last.value,
    ),
);
const step = computed(() => steps.value[position.value]);
const blocked = computed(() =>
    source.value && step.value ? reason(source.value, step.value) : "",
);
const changes = computed(() => (source.value ? interventions(steps.value, source.value) : []));
const edits = computed(() =>
    changes.value.flatMap((label, index) => (label ? [{ label, index }] : [])),
);
let sequence = 0;
function store(data: Run, index: number): void {
    const item = checkpoint(data, index, ++sequence);
    records.value = [item, ...records.value].slice(0, capacity);
    against.value = item.id;
}
function save(): void {
    if (run.value && !saved.value) {
        store(run.value, position.value);
    }
}
function move(index: number): void {
    cursor.value = index;
}
function backward(): void {
    move(position.value - 1);
}
function forward(): void {
    move(position.value + 1);
}
function seek(event: Event): void {
    if (event.target instanceof HTMLInputElement) {
        move(event.target.valueAsNumber);
    }
}
function connect(): void {
    if (mode.value !== resolve("network")) {
        mode.value = resolve("debug");
    }
}
function open(): void {
    if (step.value && !saved.value) {
        connect();
        inspect(step.value.offset, Math.max(1, step.value.layer));
        initial.value = step.value.phase === "input" ? "before" : step.value.phase;
    }
}
function fork(): void {
    if (source.value && step.value) {
        connect();
        branch(source.value, step.value);
    }
}
function resume(): void {
    cursor.value = undefined;
    chosen.value = 0;
}
watch(chosen, () => {
    cursor.value = undefined;
});
watch(run, (_, previous) => {
    if (previous && previous.passes.length > 0) {
        const origin = saved.value;
        const end = timeline(previous).length - 1;
        if (origin) {
            records.value = [origin, ...records.value.filter((item) => item !== origin)];
        }
        store(previous, origin ? end : (cursor.value ?? end));
        if (origin) {
            against.value = origin.id;
        }
    }
    resume();
});
</script>
<template>
    <details class="history" :open="isExpanded">
        <summary>Шкала времени и ветки · сохранено {{ records.length }} из {{ capacity }}</summary>
        <p>
            Прокрутка меняет только просмотр. Шаги модели управляются отдельно. Вкладка хранит
            последние {{ capacity }} записей, включая предыдущие запуски.
        </p>
        <div class="row">
            <label
                >Запись
                <select v-model="chosen">
                    <option :value="0">Текущий запуск</option>
                    <option v-for="item in records" :key="item.id" :value="item.id">
                        {{ label(item) }}
                    </option>
                </select>
            </label>
            <button
                type="button"
                :disabled="Boolean(saved) || !step || (busy && !paused)"
                @click="save"
            >
                Сохранить точку
            </button>
            <button type="button" @click="resume">К выбранному слою</button>
        </div>
        <template v-if="step && source">
            <div class="row track">
                <button type="button" :disabled="position === 0" @click="backward">← Назад</button>
                <input
                    type="range"
                    min="0"
                    :max="last"
                    :value="position"
                    aria-label="Шаг записи"
                    :aria-valuetext="title(step)"
                    @input="seek"
                />
                <button type="button" :disabled="position === last" @click="forward">
                    Вперёд →
                </button>
            </div>
            <b>{{ position + 1 }} / {{ steps.length }} · {{ title(step) }}</b>
            <label v-if="!saved && records.length">
                Сравнить с
                <select v-model="against">
                    <option v-for="item in records" :key="item.id" :value="item.id">
                        {{ `№ ${item.id}` }}
                    </option>
                </select>
            </label>
            <BranchCompare :source="source" :step="step" :comparison="comparison" />
            <div v-if="edits.length" class="row edits">
                <b>Вмешательства:</b>
                <button
                    v-for="edit in edits"
                    :key="edit.index"
                    type="button"
                    :aria-pressed="position === edit.index"
                    @click="() => move(edit.index)"
                >
                    {{ edit.index + 1 }} · {{ edit.label }}
                </button>
            </div>
            <div class="row options">
                <button v-if="!saved" type="button" @click="open">Показать слой в отладчике</button>
                <button
                    type="button"
                    :disabled="busy || !connected || pending || Boolean(blocked)"
                    @click="fork"
                >
                    Новая ветка до MLP
                </button>
            </div>
            <small v-if="saved"
                >Архив содержит показания, а не тензоры. В инспекторе остаётся текущий запуск.
            </small>
            <small v-if="blocked">{{ blocked }}</small>
            <small v-else
                >Ветка отключит автозапуск, повторит расчёт с прежними правками до выбранного слоя и
                остановится перед MLP. Задайте новую активацию или продолжите без правки.</small
            >
        </template>
        <p v-if="replaying">Повторяем шаги до развилки. F8 — остановиться раньше.</p>
    </details>
</template>
<style scoped>
.history {
    margin-block-start: 0.75rem;
}
.track {
    margin-block: 0.75rem;
}
.track input {
    flex: 1;
    min-inline-size: 4rem;
    accent-color: var(--color-action);
}
.edits {
    max-block-size: 10rem;
    overflow: auto;
}
label {
    min-inline-size: 0;
}
</style>
