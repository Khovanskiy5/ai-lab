<script setup lang="ts">
import { type Experiment, texts } from "../model/experiment";

const form = defineModel<Experiment>({ required: true });
</script>

<template>
    <label
        >Выборка · {{ texts(form.corpus).length }} из 12 фраз
        <textarea v-model="form.corpus" rows="5" required maxlength="1800" spellcheck="false" />
    </label>
    <p>По одной фразе в строке. От 2 до 12 фраз, до 32 токенов в каждой и до 192 суммарно.</p>
    <details v-if="form.mode !== 'sae'">
        <summary>Проверить гипотезу на новых фразах</summary>
        <p>
            Гипотеза: на последней позиции слева модуль активации больше, чем справа. Поставьте
            предполагаемый пример слева, контроль справа. Старайтесь сохранить последний токен.
        </p>
        <label
            >До 6 новых пар, по одной в строке. Отделяйте фразы знаком |.
            <textarea
                v-model="form.checks"
                rows="3"
                maxlength="1800"
                placeholder="let add = (x, y) => x | let subtract = (x, y) => x"
            />
        </label>
        <p>
            Фразы не должны повторяться, совпадать с выборкой или фразой для прогноза. До 32 токенов
            на фразу и до 192 на всю проверку.
        </p>
    </details>
    <div class="row">
        <label
            >Слой
            <select v-model="form.layer">
                <option v-for="n in 24" :key="n" :value="n">{{ n }}</option>
            </select>
        </label>
        <label v-if="form.mode !== 'sae'"
            >Нейрон от 0 до 4863
            <input
                v-model.number="form.neuron"
                type="number"
                min="0"
                max="4863"
                placeholder="Авто"
            />
        </label>
        <template v-if="form.mode !== 'neuron'">
            <label
                >Признак от 0 до 23
                <input
                    v-model.number="form.feature"
                    type="number"
                    min="0"
                    max="23"
                    placeholder="Авто"
                />
            </label>
            <label
                >Активных на токен, не более
                <input v-model.number="form.k" type="number" min="1" max="6" required />
            </label>
            <label
                >Шагов обучения
                <input v-model.number="form.epochs" type="number" min="1" max="64" required />
            </label>
        </template>
    </div>
    <p v-if="form.mode === 'atlas'">
        Для SAE нужны хотя бы 8 позиций с разными активациями. Задайте нейрон и оставьте признак
        пустым, чтобы выбрать его группу. Явный номер признака важнее. Если оба поля пусты, выберем
        пик в конце прогноза, а при нуле — на выборке.
    </p>
    <p v-else>
        Пустой номер — максимальная по модулю активация в конце фразы для прогноза. Если все равны
        нулю, берём максимум по выборке.
    </p>
    <div class="row">
        <label
            >Изменить
            <select v-model="form.scope">
                <option value="last">Последнюю позицию</option>
                <option value="all">Все позиции</option>
            </select>
        </label>
        <label
            >Множитель
            <select v-model="form.factor">
                <option :value="0">×0 · отключить</option>
                <option :value="0.5">×0,5 · ослабить</option>
                <option :value="1">×1 · контроль</option>
                <option :value="2">×2 · усилить</option>
                <option :value="4">×4 · усилить</option>
            </select>
        </label>
    </div>
</template>

<style scoped src="../styles/fields.css"></style>

<style scoped>
textarea {
    margin: 0;
    font-size: 15px;
}
</style>
