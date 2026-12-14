<script setup lang="ts">
import { computed, ref } from "vue";

import { degrees, type Trajectory } from "../../../contracts/geometry";
import { decimal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import type { Destination } from "../model/requests";
import { at } from "../model/vectors";
import PathHistory from "./path-history.vue";

const { data, frame, layer } = defineProps<{
    /** Прогнозы на каждом этапе. */
    data: Trajectory;
    /** Номер текущего этапа. */
    frame: number;
    /** Слой для перехода к управлению направлением. */
    layer: number;
}>();
const emit = defineEmits<{ steer: [destination: Destination]; seek: [index: number] }>();
const focus = ref(0);
const last = computed(() => data.points.length - 1);
const candidate = computed(() => at(data.candidates, focus.value));
function steer(): void {
    emit("steer", { layer, target: candidate.value.text, prompt: data.prompt });
}
function seek(index: number): void {
    emit("seek", index);
}
</script>

<template>
    <h3>К какому токену ближе состояние?</h3>
    <p>
        Лидер: <code>{{ data.leaders[frame] }}</code
        >.
        {{
            frame === last
                ? "Это итоговый прогноз Qwen."
                : "Промежуточная оценка: нормализация и выходная матрица применены досрочно."
        }}
        Выберите строку, чтобы разобрать её логит.
    </p>
    <div class="scroll">
        <table>
            <thead>
                <tr>
                    <th>Кандидат</th>
                    <th>Следующий токен</th>
                    <th>Угол</th>
                    <th>Логит</th>
                    <th>Вероятность</th>
                    <th>Место</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(c, i) in data.candidates" :key="i" :class="{ selected: i === focus }">
                    <th>
                        <button
                            type="button"
                            class="link"
                            :aria-pressed="i === focus"
                            @click="() => (focus = i)"
                        >
                            {{ c.text }}
                        </button>
                    </th>
                    <td>
                        {{ c.tokens[0]
                        }}<span v-if="c.tokens.length > 1"> (1 из {{ c.tokens.length }})</span>
                    </td>
                    <td>{{ degrees(at(c.angles, frame)) }}</td>
                    <td>{{ decimal(at(c.logits, frame)) }}</td>
                    <td>{{ percent(at(c.probabilities, frame)) }}</td>
                    <td>{{ c.ranks[frame] }}</td>
                </tr>
            </tbody>
        </table>
    </div>
    <p v-if="data.candidates.some((c) => c.tokens.length > 1)">
        <b>Важно:</b> для слов из нескольких токенов оцениваем только первый, не всё слово. Два
        слова с одинаковым первым токеном получат одинаковый прогноз.
    </p>
    <p>
        Логит <b>{{ candidate.tokens[0] }}</b> — скалярное произведение: длина после нормализации ×
        длина выходного вектора × косинус угла. Поэтому меньший угол сам по себе не гарантирует
        победу.
    </p>
    <div class="row between">
        <code
            >{{ decimal(at(data.normalized, frame)) }} × {{ decimal(candidate.length) }} × cos({{
                degrees(at(candidate.angles, frame))
            }}) ≈ {{ decimal(at(candidate.logits, frame)) }}</code
        ><button type="button" @click="steer">Изменить направление после слоя {{ layer }} →</button>
    </div>
    <PathHistory :data="data" :candidate="candidate" @seek="seek" />
</template>

<style scoped>
.selected {
    background: var(--color-wash);
}

tbody tr {
    position: relative;
}

tbody button::after {
    position: absolute;
    inset: 0;
    content: "";
}
</style>
