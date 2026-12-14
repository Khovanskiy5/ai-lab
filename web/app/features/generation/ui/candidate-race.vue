<script setup lang="ts">
import { computed, nextTick, useTemplateRef, watch } from "vue";

import { percent } from "../../../contracts/trace";
import type { Result } from "../model/generation";

const frame = defineModel<number>({ required: true });
const { node, ...controls } = defineProps<{
    /** Вероятности на каждом шаге. */ node: Result;
    /** Воспроизведение запущено. */ playing: boolean;
    /** Лаборатория видима. */ active: boolean;
    /** Нельзя добавить токен. */ blocked: boolean;
    /** Фильтры изменились. */ stale: boolean;
}>();
const emit = defineEmits<{ playback: []; stop: []; append: [id: number] }>();
const finish = computed(() => (node.leaders?.length ?? 1) - 1);
const stage = computed(() => {
    if (frame.value === 0) {
        return "Вход";
    }
    const part = frame.value % 2 === 0 ? "MLP" : "внимания";
    return `Слой ${String(Math.ceil(frame.value / 2))} · после ${part}`;
});
const racers = computed(() =>
    node.candidates
        ?.flatMap((candidate) => {
            const current = candidate.race[frame.value];
            const last = candidate.race[finish.value];
            return current && last ? [{ ...candidate, ...current, final: last.prob }] : [];
        })
        .sort((a, b) => a.rank - b.rank),
);
function stop(): void {
    emit("stop");
}
function toggle(): void {
    emit("playback");
}
function previous(): void {
    seek(frame.value - 1);
}
function next(): void {
    seek(frame.value + 1);
}
function end(): void {
    seek(finish.value);
}
function seek(index: number): void {
    stop();
    frame.value = index;
}
const offset = 5;
const ranking = useTemplateRef<HTMLTableSectionElement>("ranking");
watch(frame, async () => {
    const body = ranking.value;
    if (
        !controls.active ||
        body === null ||
        matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
        return;
    }
    const positions = Array.from(body.rows, (row) => ({ row, top: row.offsetTop }));
    await nextTick();
    for (const { row, top } of positions) {
        // Показываем направление смены места, не перекрывая числа соседних строк.
        const distance = Math.sign(top - row.offsetTop) * offset;
        if (distance !== 0 && row.isConnected) {
            row.animate(
                [{ transform: `translateY(${String(distance)}px)` }, { transform: "none" }],
                {
                    duration: 280,
                    easing: "ease-out",
                },
            );
        }
    }
});
</script>

<template>
    <section>
        <h2>Гонка кандидатов</h2>
        <p>
            Участники — лидеры на выходе до и после фильтров. Место и вероятность на шаге линзы — по
            всему словарю без фильтров. Промежуточные оценки не являются прогнозом последнего слоя.
        </p>
        <div class="row">
            <button type="button" @click="toggle">
                {{ controls.playing ? "Пауза" : "Воспроизвести" }}
            </button>
            <button type="button" :disabled="frame === 0" @click="previous">Предыдущий</button>
            <input
                v-model.number="frame"
                type="range"
                min="0"
                :max="finish"
                aria-label="Шаг линзы"
                :aria-valuetext="stage"
                @input="stop"
            />
            <button type="button" :disabled="frame === finish" @click="next">Далее</button>
            <button type="button" @click="end">К выходу</button>
        </div>
        <p>
            {{ stage }} · лидер словаря: <code>{{ node.leaders?.[frame] }}</code>
        </p>
        <div class="scroll">
            <table>
                <thead>
                    <tr>
                        <th>Токен</th>
                        <th>Место</th>
                        <th>P на шаге</th>
                        <th>P на выходе</th>
                        <th>После фильтров</th>
                    </tr>
                </thead>
                <tbody ref="ranking">
                    <tr v-for="c in racers" :key="c.id">
                        <th scope="row">{{ c.token }}</th>
                        <td>{{ c.rank }}</td>
                        <td>{{ percent(c.prob) }}</td>
                        <td>{{ percent(c.final) }}</td>
                        <td>{{ controls.stale ? "—" : percent(c.filtered) }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
        <p>
            <span v-if="!controls.stale">После фильтров осталось {{ node.kept }}. </span>Добавить
            вручную, даже вне фильтра:
        </p>
        <div class="row">
            <button
                v-for="c in node.candidates"
                :key="c.id"
                type="button"
                :disabled="controls.blocked"
                @click="() => emit('append', c.id)"
            >
                {{ c.token }}
            </button>
        </div>
    </section>
</template>

<style scoped src="../../../styles/tables.css"></style>

<style scoped>
input[type="range"] {
    flex: 1 1 12rem;
    min-width: 0;
}
</style>
