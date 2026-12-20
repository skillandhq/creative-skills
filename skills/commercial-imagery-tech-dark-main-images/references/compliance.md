# 守卫说明

这些检查在出图之前执行。默认任何一项不通过都会停止并列出原因，改好简报后用同一个任务号重跑即可。本款做的是用语和版面自查，不构成法律意见；平台规则请以各平台最新说明为准。

| 代码 | 含义 | 怎么改 |
|---|---|---|
| `HERO_PHOTO_REQUIRED` | 没有首图照片 | 在 `photos.hero.file` 填实拍文件 |
| `HERO_AI_IMAGE` | 首图被标为 AI 生成 | 换成商品实拍 |
| `HERO_REAL_PHOTO_UNCONFIRMED` | 首图缺少实拍和一致性确认 | 核对后把 `real_photo` 和 `matches_listing` 设为 `true` |
| `HERO_PHOTO_TOO_SMALL` | 首图短边不足 800 px | 换更大的照片 |
| `WHITE_BACKGROUND_REQUIRED` | 该平台首图需要白底 | 提供白底照片并设 `white_background: true` |
| `PHOTO_MATCH_UNCONFIRMED` | 其他照片未确认与实物一致 | 设 `matches_listing: true`，或标 `ai_generated: true` |
| `RIGHTS_UNCONFIRMED` | 未确认照片或商标授权 | 确认后把 `rights` 两项设为 `true` |
| `AD_LAW_ABSOLUTE_TERM` | 出现绝对化用语 | 换成可核对的事实，例如具体数值 |
| `CLAIM_NEEDS_EVIDENCE` | 对比或功效说法没有出处 | 在 `evidence` 里引用原文并写明报告和日期 |
| `EVIDENCE_SOURCE_VAGUE` | 出处太笼统 | 写出报告或记录的名称和日期 |
| `PRICE_MATH_MISMATCH` | 日常价减优惠不等于到手价 | 核对金额 |
| `PRICE_ORDER` | 到手价不低于日常价 | 核对金额或去掉划线价 |
| `STRIKE_PRICE_BASIS` | 划线价没有依据 | 填 `list_price_basis` |
| `OFFER_DATE_INVALID`、`OFFER_DATE_ORDER` | 有效期缺失、格式不对或先后颠倒 | 用 `YYYY-MM-DD` 填两个真实日期 |
| `MANUAL_UPLOAD_ONLY` | 简报要求自动上架 | 去掉该要求，上传由你完成 |
| `TEXT_TOO_LONG`、`SPEC_VALUE_TOO_LONG` | 文字超出版面 | 按提示的宽度单位缩短 |
| `UNSAFE_TEXT` | 文字里有标记、链接写法或不可见字符 | 改成纯文字 |

只作提示、不拦截的项：

- `NUMBER_NOT_IN_SPECS`：图上的某个数字不在规格表里，请对照你的资料。
- `THIRD_PARTY_MARK`：文案里可能有他人商标，请列入 `third_party_marks` 并只用于说明兼容性。
- `AI_IMAGE_LABELLED`：该照片已加「AI 生成示意图」标签。
- `ACCENT_CALIBRATED`：自定义强调色已提亮以达到 4.5:1 对比度。

`--compliance-mode warn` 只把 `AD_LAW_ABSOLUTE_TERM` 和 `CLAIM_NEEDS_EVIDENCE` 降为提示，其余守卫不受影响。

渲染后还有一轮版面核对：文字溢出、文字互相重叠、超出画布、字号低于分级下限、图片未载入，任何一项出现都不会交付。
