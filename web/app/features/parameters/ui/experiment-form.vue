<script setup lang="ts">
import { computed } from "vue";

import { columns, type Experiment, rows, type Settings, valid } from "../model/experiment";

const settings = defineModel<Settings>({ required: true });
const { kind, limits, ...status } = defineProps<{
    /** Тип опыта. */
    kind: Experiment;
    /** Размеры модели. */
    limits: { count: number; heads: number };
    /** Можно начать расчёт. */
    ready: boolean;
}>();
const emit = defineEmits<{ calculate: [] }>();
const enabled = computed(() => status.ready && valid(settings.value, kind));
function calculate(): void {
    if (enabled.value) {
        emit("calculate");
    }
}
function multiplier(value: number): string {
    if (value === 0) {
        return "0 · убрать";
    }
    if (value === 1) {
        return "1 · контроль";
    }
    return value === -1 ? "−1 · сменить знак" : `× ${String(value)}`;
}
</script>

<template>
    <p v-if="kind === 'weight'">
        Проверим один вес выходной матрицы MLP. Как изменится прогноз, если убрать связь одного
        нейрона с одной координатой? Остальные веса остаются прежними.
    </p>
    <p v-if="kind === 'matrix'">
        Все позиции входной фразы, одна голова одного слоя. Выберите строку и источник.
    </p>
    <p v-if="kind === 'space'">Сравните начальные векторы разных токенов фразы, до первого слоя.</p>
    <p v-if="kind === 'scan'">
        По одному исключим каждый слой, затем по одной голове на выбранном слое. Сравним с обычным
        прогнозом для этой же фразы.
    </p>
    <input
        v-model="settings.prompt"
        class="phrase"
        aria-label="Текст эксперимента"
        maxlength="400"
        @keydown.enter="calculate"
    />
    <div class="row">
        <label v-if="kind !== 'space'"
            >Слой
            <select v-model="settings.layer">
                <option v-for="i in limits.count" :key="i" :value="i">{{ i }}</option>
            </select></label
        >
        <label v-if="kind === 'matrix'"
            >Голова
            <select v-model="settings.head">
                <option v-for="i in limits.heads" :key="i" :value="i">{{ i }}</option>
            </select></label
        >
        <template v-if="kind === 'weight'">
            <label
                ><input v-model="settings.automatic" type="checkbox" /> Найти наибольший вклад по
                модулю</label
            >
            <template v-if="!settings.automatic"
                ><label
                    >Строка
                    <input
                        v-model.number="settings.row"
                        type="number"
                        min="0"
                        :max="rows - 1" /></label
                ><label
                    >Нейрон
                    <input
                        v-model.number="settings.column"
                        type="number"
                        min="0"
                        :max="columns - 1" /></label
            ></template>
            <label
                >Множитель
                <select v-model="settings.factor">
                    <option v-for="k in [0, -1, 0.5, 1, 2, 5]" :key="k" :value="k">
                        {{ multiplier(k) }}
                    </option>
                </select></label
            >
        </template>
        <button type="button" class="primary" :disabled="!enabled" @click="calculate">
            {{ kind === "weight" ? "Проверить вес" : "Рассчитать" }}
        </button>
    </div>
    <p v-if="kind === 'weight'">
        Автовыбор ищет самое большое произведение «активация × вес» на последней позиции. Это не
        обязательно самый влиятельный параметр для ответа.
    </p>
</template>

<style scoped>
.phrase {
    inline-size: 100%;
    font: inherit;
    font-size: 1.125rem;
    border: 1px solid var(--color-edge);
    background: var(--color-bg);
    color: var(--color-ink);
    border-radius: 0.5rem;
    padding: 0.625rem;
    margin-block-end: 0.75rem;
}
</style>
