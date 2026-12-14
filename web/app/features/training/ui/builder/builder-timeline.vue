<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";

import type { Result } from "../../model/builder";
import { fmt, signed } from "../../model/numbers";
import BuilderLinks from "./builder-links.vue";

const playing = defineModel<boolean>({ required: true });
const { result, ...status } = defineProps<{
    /** Состояние учебной модели. */
    result: Result;
    /** Запрос невозможен, включая ожидание ответа. */
    disabled: boolean;
    /** Вкладка конструктора открыта. */
    active: boolean;
}>();
const emit = defineEmits<{ request: [options: Record<string, unknown>] }>();
const phases = {
    built: "Модель собрана",
    forward: "Прямой проход",
    backward: "Обратный проход",
    updated: "Веса обновлены",
};
const commands = { built: "forward", forward: "backward", backward: "update", updated: "forward" };
const durations = { train: 1500, replay: 700 };
const mode = ref<keyof typeof durations>();
watch(mode, (value) => {
    playing.value = Boolean(value);
});
const destination = ref(0);
const timeline = computed(() => result.timeline);
const difference = computed(
    () => (result.history.at(-1) ?? timeline.value.loss) - timeline.value.loss,
);
const partial = computed(() => result.phase === "forward" || result.phase === "backward");
const locked = computed(() => status.disabled || partial.value || Boolean(mode.value));
let timer: ReturnType<typeof setTimeout> | undefined;
function stop(): void {
    clearTimeout(timer);
    mode.value = undefined;
}
function request(options: Record<string, unknown>): void {
    emit("request", options);
}
function pin(): void {
    emit("request", { operation: "bookmark" });
}
function seek(step: number): void {
    emit("request", { operation: "restore", step });
}
function move(event: Event): void {
    if (event.target instanceof HTMLInputElement) {
        destination.value = event.target.valueAsNumber;
    }
}
function restore(): void {
    seek(destination.value);
}
function rewind(): void {
    seek(timeline.value.reference);
}
function advance(): void {
    if (!status.active || status.disabled) {
        stop();
        return;
    }
    if (mode.value === "replay") {
        seek(result.steps + 1);
    } else {
        emit("request", { operation: commands[result.phase] });
    }
}
function animate(): void {
    mode.value = "train";
    advance();
}
function play(): void {
    mode.value = "replay";
    advance();
}
watch(() => status.active, stop);
watch(
    () => result,
    () => {
        clearTimeout(timer);
        destination.value = result.steps;
        if (!mode.value) {
            return;
        }
        const isDone =
            mode.value === "train"
                ? result.phase === "updated"
                : result.steps >= timeline.value.last;
        if (isDone || !status.active || result.phase === "built") {
            stop();
            return;
        }
        timer = setTimeout(advance, durations[mode.value]);
    },
    { immediate: true },
);
onBeforeUnmount(stop);
</script>
<template>
    <section>
        <div class="row between">
            <h3>Как меняются связи · шаг {{ result.steps }}</h3>
            <button v-if="mode" type="button" @click="stop">Пауза анимации</button>
            <button
                v-else
                type="button"
                :disabled="status.disabled || result.steps >= result.limit"
                @click="animate"
            >
                ▶ Показать один шаг
            </button>
        </div>
        <p aria-live="polite">
            <b>{{ phases[result.phase] }}.</b>
            <template v-if="result.phase === 'forward'">
                Веса ещё не менялись. Модель вычислила ошибку
                {{ fmt(result.training_loss) }}.</template
            >
            <template v-else-if="result.phase === 'backward'">
                Градиент показывает, как меняется ошибка при малом увеличении веса.</template
            >
            <template v-else-if="result.phase === 'updated'">
                Показаны градиенты до обновления и новые значения весов.</template
            >
            <template v-else>
                «Показать один шаг» выполнит прогноз, расчёт градиентов и обновление
                весов.</template
            >
        </p>
        <BuilderLinks
            :result="result"
            :disabled="status.disabled || Boolean(mode)"
            @request="request"
        />
        <hr />
        <h3>Контрольная точка · шаг {{ timeline.reference }}</h3>
        <p>
            Ошибка без dropout: {{ fmt(timeline.loss) }} → {{ fmt(result.history.at(-1)) }} ({{
                signed(difference)
            }}). Кнопка «Разница с точкой» сравнивает каждый вес выбранной строки.
        </p>
        <div class="row">
            <button
                type="button"
                :disabled="locked || result.steps === timeline.reference"
                @click="pin"
            >
                Закрепить шаг {{ result.steps }}
            </button>
            <button
                type="button"
                :disabled="locked || result.steps === timeline.reference"
                @click="rewind"
            >
                Вернуться к точке
            </button>
        </div>
        <p>
            Перемотка восстанавливает модель, оптимизатор и генератор dropout. Между снимками шаги
            повторяются. Всё хранится до новой сборки или отключения.
        </p>
        <div class="row">
            <label
                >Шаг {{ destination }} из {{ timeline.last }}
                <input
                    :disabled="locked || !timeline.last"
                    type="range"
                    min="0"
                    :max="timeline.last"
                    :value="destination"
                    @input="move"
                />
            </label>
            <button
                type="button"
                :disabled="locked || destination === result.steps"
                @click="restore"
            >
                Восстановить шаг {{ destination }}
            </button>
            <button type="button" :disabled="locked || result.steps >= timeline.last" @click="play">
                ▶ До конца записи
            </button>
        </div>
        <p v-if="partial">Для перемотки завершите обновление весов.</p>
    </section>
</template>
