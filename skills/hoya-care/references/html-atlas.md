# HTML 养护图鉴导出
默认聊天仍返回文字版；仅用户要求保存 HTML/打印图鉴时使用。HTML 是结构化文本与真实授权照片的排版，不用 AI 重新生成植物。按完整养护卡模板撰写 JSON，包括身份不确定性、温湿度/VPD、普通与精品、花多多/好康多互斥剂量、风险、速查及来源；不要因导出而删掉必填项。见 [atlas-input.json](../assets/atlas-input.json)。

python scripts/hoya_atlas.py --input atlas.json --output violet.html （需要时 --image-dir 用户授权图片目录）

- JSON title、subtitle、label（两行字符串列表）、sections（heading、paragraphs、可选 table.headers / table.rows）、sources（label/url）、images（file/caption/source_url/rights/role）。没有可信照片就 images=[]，写明缺失。role 仅 plant/leaf/flower/species-flower；species-flower 必须注明原种参考非克隆。仅用户明确授权或确认有合法使用权的本地 JPEG/PNG；不下载、不访问远程图片、不用SVG/外部HTML或脚本。图片文件相对 --image-dir，解析后必须仍在此目录；最大单图8MiB、总16MiB，检查文件签名；source_url 可留空（用户自有照片），其余来源保留。
- 输出是自包含 UTF-8 HTML，CSS 内联、离线打开、A4打印，浏览器仅在用户主动点击 HTTPS/HTTP 来源链接时导航。所有文字/属性转义，禁止 javascript/file URL、内嵌用户原始 HTML；CSP 禁止脚本与远程资源。不会在默认位置保存，不覆盖既有文件。
- 脚本只验证结构和文件安全边界，不能证明图片真实/授权、图文物种一致或养护数据正确；Codex须人工核查并列缺口。不得公开未授权照片、私人路径、EXIF敏感信息；嵌入原图可能含元数据，公开前用户须提供已去除敏感元数据的副本。若无授权则仅显示文字及可核查来源链接。
