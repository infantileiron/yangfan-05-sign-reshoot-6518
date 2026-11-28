import { api } from '../api/workspace.js';
import { table } from '../components/common/table.js';
import { empty, heading } from '../components/common/heading.js';
import { bindForm, notice } from '../hooks/forms.js';
import { columnNames } from '../types/profile.js';
import { escapeHtml as e, timeText } from '../utils/format.js';

export async function flowsPage(profile, account) {
  const overview = await api.flows();
  const intake = account.role === 'analyst' ? `<details class="intake" open>
    <summary>补录流转记录</summary>
    <form id="flows-form">
      <label>批次名称<input name="name" maxlength="100" required></label>
      <label>选取 CSV 文件<input name="file" type="file" accept=".csv,text/csv" required></label>
      <p class="muted">表头字段按此顺序排列</p><code class="header-example">${e(columnNames(profile.flow_columns))}</code>
      <div class="form-error" data-error role="alert"></div><button type="submit">保存补录</button>
    </form></details>` : '';
  return {
    html: heading(profile.labels.flows, profile.flows_intro) +
      `<div class="board"><aside class="side"><h2>认牌现状</h2>
      <dl class="meta"><dt>认牌版本</dt><dd>V${e(overview.version)}</dd>
      <dt>流转记录</dt><dd>${e(overview.count)} 条</dd>
      <dt>实物牌</dt><dd>${e(overview.signs)} 块</dd>
      <dt>已认照片</dt><dd>${e(overview.photos)} 张</dd></dl>
      <p class="muted">同一块牌的历史照片归同组，认不出实物的照片先搁置。</p>${intake}</aside>
      <section class="work"><div class="work-head"><h2>流转记录</h2></div>
      ${overview.records.length ? table([
        { key: 'record_id', label: '流转号' }, { key: 'sign_id', label: '实物牌号' },
        { key: 'sample_id', label: '照片号' }, { key: 'station', label: '登记布点' },
        { key: 'author', label: '录入' }, { key: 'created_at', label: '时间' },
      ], overview.records, (row, column, value) => column.key === 'created_at' ? e(timeText(value)) : e(value)) :
      empty('还没有流转记录', '分析员可补录巡拍班的流转记录，把照片号认到实物牌。')}
      </section></div>`,
    mount(root, refresh) {
      bindForm(root, 'flows-form', async data => {
        const file = data.get('file');
        if (!file || file.size > 4_000_000) throw new Error('请选择不超过 4 MB 的 CSV 文件。');
        const saved = await api.importFlows({ name: data.get('name'), csv: await file.text() });
        notice(`已补录 ${saved.created} 条，跳过重复 ${saved.skipped} 条` +
          (saved.invalidated.length ? `，${saved.invalidated.length} 单复盘成绩标为失效` : '') + '。');
        refresh();
      });
    },
  };
}
