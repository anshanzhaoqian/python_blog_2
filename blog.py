import os
import re
import html
from datetime import datetime
from jinja2 import Environment, FileSystemLoader

# --- 1. 配置参数 ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, 'dist')
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
NUMBER_FILE = os.path.join(BASE_DIR, 'number.txt')


def read_post_count():
    """从 number.txt 读取数据项数量。"""
    with open(NUMBER_FILE, 'r', encoding='utf-8') as f:
        text = f.read().strip()

    if not text.isdigit():
        raise ValueError("number.txt 中应只包含一个非负整数，表示数据项数量")

    return int(text)


def make_title(text, index):
    """用正文的第一句话作为标题；太长则截断，空文件则用序号兜底。"""
    lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
    if not lines:
        return f"第 {index} 篇"

    first_sentence = re.split(r'[。！？!?]', lines[0])[0].strip() or lines[0]
    if len(first_sentence) > 30:
        return first_sentence[:30] + '…'
    return first_sentence


def make_summary(text, limit=80):
    """取正文前若干字符作为首页摘要。"""
    plain = re.sub(r'\s+', ' ', text.strip())
    if len(plain) > limit:
        return plain[:limit] + '…'
    return plain


def text_to_html(text):
    """把纯文本按空行分段，转成安全的 HTML 段落（转义特殊字符）。"""
    paragraphs = re.split(r'\n\s*\n', text.strip())
    result = []
    for paragraph in paragraphs:
        if not paragraph.strip():
            continue
        escaped = html.escape(paragraph.strip()).replace('\n', '<br>')
        result.append(f'<p>{escaped}</p>')
    return '\n'.join(result)


def load_posts_from_files():
    """读取 number.txt 指定的数量，依次从 1.txt、2.txt ... 中读取文章。"""
    count = read_post_count()
    posts = []

    for index in range(1, count + 1):
        file_path = os.path.join(BASE_DIR, f'{index}.txt')

        if not os.path.isfile(file_path):
            print(f"警告：找不到 {file_path}，已跳过。")
            continue

        with open(file_path, 'r', encoding='utf-8') as f:
            raw_text = f.read()

        if not raw_text.strip():
            print(f"警告：{file_path} 内容为空，已跳过。")
            continue

        # 模板需要 created_at，这里用文件修改时间作为发布时间
        created_at = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime('%Y-%m-%d %H:%M:%S')

        posts.append({
            'id': index,
            'title': make_title(raw_text, index),
            'content': text_to_html(raw_text),
            'summary': make_summary(raw_text),
            'created_at': created_at,
        })

    return posts


def main():
    # 确保输出目录存在
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    # --- 2. 初始化 Jinja2 模板环境 ---
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    index_template = env.get_template('index.html')
    detail_template = env.get_template('detail.html')

    # --- 3. 获取数据 ---
    print("正在从本地 txt 文件读取文章数据...")
    posts = load_posts_from_files()
    if not posts:
        print("未找到任何文章，请检查 number.txt 以及对应的 1.txt、2.txt ... 文件。")
        return

    # --- 4. 生成文章详情页 (detail.html) ---
    print(f"开始生成详情页，共 {len(posts)} 篇...")
    for post in posts:
        # 沿用原来的文件命名，如 dist/post_1.html
        file_name = f"post_{post['id']}.html"
        file_path = os.path.join(OUTPUT_DIR, file_name)

        # 渲染单篇文章
        html_content = detail_template.render(post=post)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        print(f" 已生成详情页: {file_path}")

    # --- 5. 生成博客首页 (index.html) ---
    print("开始生成首页...")
    index_html_content = index_template.render(posts=posts)
    index_path = os.path.join(OUTPUT_DIR, 'index.html')
    with open(index_path, 'w', encoding='utf-8') as f:
        f.write(index_html_content)
    print(f" 成功生成首页: {index_path}")

    print("\n静态网站生成完毕！请查看 'dist/' 文件夹。")


if __name__ == '__main__':
    main()
