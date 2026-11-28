import { decisions, scoreStates, stages } from '../../constants/enums.js';
import { escapeHtml as e } from '../../utils/format.js';

export const status = value => `<span class="status s-${e(value)}">${e(stages[value] ?? decisions[value] ?? value)}</span>`;

export const score = value => value ? `<span class="status sc-${e(value)}">${e(scoreStates[value] ?? value)}</span>` : '';
