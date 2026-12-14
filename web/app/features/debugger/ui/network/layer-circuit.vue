<script setup lang="ts">
import { leader, number } from "../../model/network";
import { session } from "../../model/session";
import ActivationEditor from "../inspector/activation-editor.vue";

const { masked } = defineProps<{
    /** Номер головы, выход которой занулён на этом слое. */
    masked: number;
}>();
const emit = defineEmits<{ attention: []; neuron: [index: number] }>();
const {
    frame,
    head_count: heads,
    neurons,
    width,
    selected_layer: layer,
    layer_count: count,
} = session();
function attention(): void {
    emit("attention");
}
function all(): void {
    emit("neuron", 0);
}
</script>
<template>
    <p>
        Показана последняя позиция. На каждом разветвлении модель сохраняет исходный вектор и
        прибавляет к нему поправку.
    </p>
    <div class="state">
        <b>Вход · {{ width }} чисел</b>
        <span v-if="frame">Длина {{ number(frame.before.norm) }} · {{ leader(frame.before) }}</span>
    </div>
    <p v-if="frame?.bypass" class="state">↓ Слой отключён. Вход передаётся без изменений.</p>
    <template v-else>
        <div class="fork">
            <span>Вход</span>
            <button type="button" :disabled="!frame?.attention" @click="attention">
                RMSNorm → Q, K, V<br />
                <b>Раскрыть головы внимания ({{ heads }})</b><br />
                <span v-if="masked">Голова {{ masked }} отключена<br /></span>
                Проекция · длина поправки {{ number(frame?.attention_delta) }}
            </button>
        </div>
        <div class="state">
            <b>⊕ Первая сумма</b>
            <span v-if="frame?.middle"
                >Длина {{ number(frame.middle.norm) }} · {{ leader(frame.middle) }}</span
            >
        </div>
        <div class="fork">
            <span>Сумма 1</span>
            <div class="mlp">
                <b>RMSNorm → MLP · {{ neurons }} нейрона</b>
                <template v-if="frame?.neurons?.length">
                    <small
                        >Самые большие активации по модулю. Выберите нейрон, чтобы открыть его в
                        векторе.</small
                    >
                    <div class="units">
                        <button
                            v-for="[index, value] in frame.neurons"
                            :key="index"
                            type="button"
                            @click="() => emit('neuron', index)"
                        >
                            № {{ index }}: {{ number(value) }}
                        </button>
                    </div>
                    <button class="link" type="button" @click="all">Все нейроны MLP →</button>
                </template>
                <small v-else>Активаций пока нет. На паузе нажмите «Шаг».</small>
                <span>Проекция · длина поправки {{ number(frame?.mlp_delta) }}</span>
            </div>
        </div>
        <div class="state">
            <b>⊕ Вторая сумма</b>
            <span v-if="frame?.edit"
                >Правка № {{ frame.edit.neuron }}: {{ number(frame.edit.before) }} →
                {{ number(frame.edit.after) }}</span
            >
            <span v-if="frame?.patched">Результат заменён выходом из закреплённого прохода.</span>
        </div>
    </template>
    <div v-if="frame?.end" class="state">
        <b>↓ {{ layer === count ? "К итоговому прогнозу" : `В слой ${layer + 1}` }}</b>
        <span>Длина {{ number(frame.end.norm) }} · {{ leader(frame.end) }}</span>
    </div>
    <ActivationEditor />
</template>
<style scoped>
.state,
.mlp {
    display: grid;
    gap: 0.25rem;
    text-align: center;
    padding: 0.625rem;
    font-size: 0.875rem;
    border-radius: 0.625rem;
}
.state {
    background: var(--color-wash);
    margin: 0;
}
.fork {
    display: grid;
    grid-template-columns: 1fr minmax(0, 4fr);
    gap: 0.5rem;
    padding-block: 1.5rem;
}
.fork > * {
    position: relative;
    align-content: center;
}
.fork > span {
    font-size: 0.8125rem;
    text-align: center;
    border: 1px dashed var(--color-muted);
    border-radius: 0.625rem;
}
.fork > *::before,
.fork > *::after {
    content: "↓";
    position: absolute;
    inset-inline-start: 50%;
    transform: translateX(-50%);
    color: var(--color-action);
    line-height: 1.5rem;
    font-size: 1.125rem;
}
.fork > *::before {
    inset-block-end: 100%;
}
.fork > *::after {
    inset-block-start: 100%;
}
.mlp {
    border: 1px solid var(--color-edge);
}
.units {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(5rem, 100%), 1fr));
    gap: 0.375rem;
}
.units button {
    padding-inline: 0.125rem;
}
</style>
