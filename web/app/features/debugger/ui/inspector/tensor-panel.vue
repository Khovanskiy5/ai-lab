<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { type Frame, type Snapshot } from "../../../../contracts/trace";
import { operand, rawKey } from "../../model/equation-vectors";
import { explanations } from "../../model/operations";
import AttentionTerms from "./attention-terms.vue";
import ResidualSums from "./residual-sums.vue";
import TensorReadout from "./tensor-readout.vue";
import TensorSource from "./tensor-source.vue";

const head = defineModel<number>("head", { required: true });
const { data, frame, tokens, attention, initial } = defineProps<{
    /** Снимок тензоров выбранного слоя. */
    data: Snapshot;
    /** Запись вычислений слоя для текущего токена. */
    frame: Frame;
    /** Входные токены в порядке следования. */
    tokens: string[];
    /** Число голов внимания и номер отключённой головы. */
    attention: { heads: number; masked: number };
    /** Операция, с которой открывается инспектор. */
    initial: string;
}>();
const stage = ref("");
watch(
    () => initial,
    (key) => {
        stage.value = key;
    },
    { immediate: true },
);
const position = ref(0);
watch(
    () => tokens.length,
    (length) => {
        position.value = Math.max(0, length - 1);
    },
    { immediate: true },
);
const coord = ref(0);
const table = ref(false);
const names = computed(() => {
    const d = data;
    return [
        ["before", "Вход", d.before],
        ["norm", "RMSNorm", d.norm],
        ["raw_q", "Q до RoPE", operand(d, "raw_q")],
        ["q", "Запрос Q", d.q],
        ["raw_k", "K до RoPE", rawKey(d, position.value)],
        ["k", "Ключ K", d.k?.[position.value]],
        ["v", "Значение V", d.v?.[position.value]],
        ["logits", "Оценки Q · K", d.logits],
        ["weights", "Веса softmax", d.weights],
        ["mixed", "Смесь одной головы", d.mixed],
        ["attention_out", "Проекция всех голов", d.attention_out],
        ["middle", "Первая сумма", d.middle],
        ["post_norm", "RMSNorm перед MLP", d.post_norm],
        ["gate", "Вентиль MLP", operand(d, "gate")],
        ["up", "Расширение MLP", operand(d, "up")],
        ["neurons", "Нейроны MLP", d.neurons],
        ["mlp_out", "Добавка MLP", d.mlp_out],
        ["end", "Выход", d.end],
    ] as const;
});
const entry = computed(
    () => names.value.find((x) => x[0] === stage.value && x[2] !== undefined) ?? names.value[0],
);
const descriptions: Record<string, string> = {
    ...explanations,
    raw_q: "Линейная проекция входа последней позиции в запрос до поворота.",
    raw_k: "Линейная проекция входа выбранного источника в ключ до поворота.",
    logits: "Координата — индекс источника с нуля. Сравниваем запрос с его ключом.",
    weights: "Координата — индекс источника с нуля. Softmax учитывает оценки всех позиций.",
    gate: "Первая ветвь MLP перед нелинейной функцией SiLU.",
    up: "Вторая ветвь MLP умножается на результат SiLU.",
};
const selection = computed(() => ({
    snapshot: data,
    stage: entry.value[0],
    position: position.value,
    frame,
    isMasked: head.value === attention.masked,
}));
const isLoading = computed(() => data.head !== undefined && data.head !== head.value);
const values = computed(() => entry.value[2] ?? []);
// У оценок и весов координата — сам источник, а не канал внутри головы.
const isToken = computed(() => entry.value[0] === "logits" || entry.value[0] === "weights");
const coordinate = computed({
    get: () => (isToken.value ? position.value : coord.value),
    set: (value: number) => {
        if (isToken.value) {
            position.value = value;
        } else {
            coord.value = value;
        }
    },
});
watch(values, (vector) => {
    coordinate.value = Math.max(0, Math.min(coordinate.value, vector.length - 1));
});
const delta = computed(() => {
    const key = entry.value[0];
    if (key !== "end" && key !== "middle") {
        return null;
    }
    const previous = key === "end" ? data.middle : data.before;
    const before = previous?.[coord.value];
    const after = values.value[coord.value];
    return before === undefined || after === undefined ? null : after - before;
});
function toggle(): void {
    table.value = !table.value;
}
function choose(i: number): void {
    position.value = i;
    stage.value = "v";
}
</script>
<template>
    <div class="row between">
        <h3>Инспектор · последняя позиция</h3>
        <button type="button" @click="toggle">
            {{ table ? "Тепловая карта" : "Таблица чисел" }}
        </button>
    </div>
    <p>
        Вектор — список чисел. Выберите операцию, затем одну ячейку. Индексы координат начинаются с
        нуля. Доступны только уже вычисленные данные.
    </p>
    <div class="row operations">
        <template v-for="[key, label, vector] in names" :key="key"
            ><button
                v-if="vector"
                type="button"
                :aria-pressed="entry[0] === key"
                @click="() => (stage = key)"
            >
                {{ label }}
            </button></template
        >
    </div>
    <p>
        {{
            frame.bypass ? "Этот блок отключён. Выход совпадает с входом." : descriptions[entry[0]]
        }}
    </p>
    <TensorSource
        v-if="data.q"
        v-model:position="position"
        v-model:head="head"
        :heads="attention.heads"
        :tokens="tokens"
    />
    <p v-if="isLoading" role="status">Загружаем выбранную голову…</p>
    <TensorReadout
        v-else
        v-model:coord="coordinate"
        :selection="selection"
        :label="entry[1]"
        :values="values"
        :table="table"
        :delta="delta"
    />
    <AttentionTerms
        v-if="!isLoading && data.weights && data.q && data.v && data.mixed && data.logits"
        :data="data"
        :head="head"
        :masked="attention.masked"
        :tokens="tokens"
        :position="position"
        @choose="choose"
    />
    <ResidualSums
        v-if="data.middle && data.attention_out && !isToken && coord < data.before.length"
        :data="data"
        :frame="frame"
        :coord="coord"
    />
</template>
<style scoped>
.operations {
    gap: 5px;
}
.operations button {
    padding: 5px 8px;
    font-size: 13px;
}
.options {
    margin: 12px 0;
}
</style>
