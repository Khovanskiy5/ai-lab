<script setup lang="ts">
import { computed } from "vue";

import { kinds, type Result, tasks } from "../../model/builder";
import { fmt, memory } from "../../model/numbers";

const { result, ...status } = defineProps<{
    /** Текущий снимок модели. */
    result: Result;
    /** Запросы к модели временно недоступны. */
    disabled: boolean;
}>();
const emit = defineEmits<{ request: [options: Record<string, unknown>] }>();
const operations = [
    {
        id: "forward",
        title: "Прогноз",
        hint: "Посчитаем ошибку и запомним промежуточные значения.",
    },
    {
        id: "backward",
        title: "Градиенты",
        hint: "Найдём, как каждый вес влияет на ошибку. Веса пока не меняются.",
    },
    {
        id: "update",
        title: "Обновление",
        hint: "Оптимизатор изменит веса. Сравните ошибку до и после.",
    },
] as const;

const phases = { built: 0, forward: 1, backward: 2, updated: 0 } as const;
const dimensions = computed(() => result.config.width / result.config.heads);
const next = computed(() => phases[result.phase]);
const remaining = computed(() => result.limit - result.steps);
function train(count: number): void {
    emit("request", { operation: "train", steps: Math.min(count, remaining.value) });
}
</script>

<template>
    <section>
        <div class="row between">
            <h3>Шагов сделано: {{ result.steps }} из {{ result.limit }}</h3>
            <small
                >{{ result.config.optimizer }} · скорость {{ fmt(result.config.rate) }} · dropout
                {{ fmt(result.config.dropout) }}</small
            >
        </div>
        <p>
            <strong>{{ tasks[result.config.task] }}</strong>
        </p>
        <p v-if="result.config.blocks">
            Вход {{ result.config.width }} →
            <span v-for="(node, i) in result.config.blocks" :key="i">
                {{ i + 1 }}. {{ kinds[node.kind] }} ({{ node.width }})
                <template v-if="node.skip !== null">с суммой от №{{ node.skip }}</template> →
            </span>
            норма → словарь {{ result.vocab }}
        </p>
        <p v-else>
            {{ result.config.layers }} бл. × {{ result.config.width }} ·
            {{
                result.config.attention
                    ? `голов: ${result.config.heads}, по ${dimensions} координат`
                    : "без внимания"
            }}
            · MLP {{ result.config.mlp }} ({{ result.config.activation }}) ·
            {{ result.config.residual ? "с обходом" : "без обхода" }} · контекст
            {{ result.config.context }} · словарь {{ result.vocab }}
        </p>
        <details>
            <summary>
                {{ fmt(result.parameters) }} параметров · {{ memory(result.weight_bytes) }} весов
            </summary>
            <p>
                При 32 битах на число веса и градиенты занимают
                {{ memory(result.weight_bytes * 2) }}.
                <template v-if="result.config.optimizer !== 'SGD'">
                    Две оценки моментов добавляют ещё
                    {{ memory(result.weight_bytes * 2) }} после первого обновления.
                </template>
                Это оценка без активаций, служебных данных и снимков.
            </p>
        </details>
        <div class="phases">
            <button
                v-for="(op, i) in operations"
                :key="op.id"
                type="button"
                :class="{ primary: next === i }"
                :disabled="status.disabled || next !== i || !remaining"
                @click="() => emit('request', { operation: op.id })"
            >
                {{ i + 1 }}. {{ op.title }}
            </button>
        </div>
        <div aria-live="polite">
            <p v-if="remaining"><strong>Дальше:</strong> {{ operations[next].hint }}</p>
            <p v-else>Лимит достигнут. Можно изучить результаты или собрать модель заново.</p>
            <p v-if="result.training_loss !== null">
                Ошибка учебного прохода: <strong>{{ fmt(result.training_loss) }}</strong
                >.
                <template v-if="result.config.dropout"
                    >При обучении dropout случайно обнуляет часть выходов ветвей.</template
                >
                <template v-if="result.phase === 'updated'">
                    Проход выполнен до изменения весов.</template
                >
            </p>
        </div>
        <div class="row">
            <button
                v-for="n in result.test && remaining > 10 ? [1, 10, 50] : [1, 10]"
                :key="n"
                type="button"
                :disabled="
                    status.disabled || next !== 0 || !remaining || (n > 1 && remaining === 1)
                "
                @click="() => train(n)"
            >
                {{ n === 1 ? "Полный шаг" : `Серия: ${Math.min(n, remaining)} шагов` }}
            </button>
            <small>После серии показан последний шаг.</small>
        </div>
    </section>
</template>

<style scoped>
.phases {
    display: flex;
    margin-top: 14px;
    flex-wrap: wrap;
    gap: 8px;
}
.phases button {
    flex: 1 1 128px;
}
@media (max-width: 600px) {
    .phases {
        flex-direction: column;
    }
    .phases button {
        flex: auto;
    }
}
</style>
