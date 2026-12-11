"""Giải nén chuỗi lệnh di chuyển cho robot xếp hàng trong kho Tiki."""

INVALID = "Chuỗi lệnh không hợp lệ"
MOVES = "LRUD"

def _read_repeat_value(commands, start, end):
    """Đọc số lặp dương từ chữ số ASCII; O(q) lượt, q là số chữ số."""
    repeat = 0
    for position in range(start, end):
        repeat = repeat * 10 + (ord(commands[position]) - ord("0"))
    return repeat



def _decode_v1_impl(commands, stats=None):
    """Giải pháp 1: phân tích cú pháp đệ quy, mỗi cấp xử lý một đoạn ngoặc.
    Thời gian O(n + d*m) trong trường hợp lồng d cấp với chuỗi trung gian dài m;
    bộ nhớ phụ cực đại O(n + m + d): các phần đã đọc, một số chuỗi tạm và d lời gọi.
    """
    if not isinstance(commands, str):
        raise ValueError(INVALID)

    index = 0

    def parse_sequence(is_nested=False):
        """Đọc một đoạn đến dấu ']' hoặc hết chuỗi; dùng đệ quy theo độ sâu d."""
        nonlocal index
        parts = []

        while index < len(commands):
            char = commands[index]

            if char in MOVES:
                parts.append(char)
                index += 1

            elif "0" <= char <= "9":
                number_start = index
                while index < len(commands) and "0" <= commands[index] <= "9":
                    index += 1

                repeat = _read_repeat_value(commands, number_start, index)

                if repeat <= 0 or index >= len(commands) or commands[index] != "[":
                    raise ValueError(INVALID)

                index += 1  # Bỏ qua dấu '['.
                nested_text = parse_sequence(True)
                # Nhóm rỗng luôn giải nén thành chuỗi rỗng, không nhân chuỗi lớn.
                expanded = nested_text * repeat if nested_text else ""

                # Đếm số ký tự được tạo khi nhân chuỗi và ghép các phần.
                if stats is not None:
                    stats["copied_chars"] += len(expanded)

                parts.append(expanded)

            elif char == "]":
                if not is_nested:
                    raise ValueError(INVALID)

                index += 1
                decoded = "".join(parts)
                if stats is not None:
                    stats["copied_chars"] += len(decoded)
                return decoded

            else:
                # Bao gồm '[' đứng riêng và mọi ký tự ngoài LRUD, chữ số, [].
                raise ValueError(INVALID)

        if is_nested:
            raise ValueError(INVALID)  # Thiếu dấu ']'.

        decoded = "".join(parts)
        if stats is not None:
            stats["copied_chars"] += len(decoded)
        return decoded

    return parse_sequence(False)


def decode_v1(commands):
    """Giải pháp đệ quy: hàm gọi lại chính nó khi gặp k[...].
    Thời gian O(n + d*m) do có thể tạo lại chuỗi trung gian ở mỗi tầng;
    bộ nhớ phụ cực đại O(n + m + d), gồm các phần kết quả và d tầng lời gọi.
    Không phù hợp với nesting rất sâu vì có thể chạm giới hạn đệ quy Python.
    """
    return _decode_v1_impl(commands)


def _parse_tree_v2(commands, stats=None):
    """Đọc một lượt, O(n) thời gian và O(n + d) bộ nhớ cho cây cùng stack parse."""
    if not isinstance(commands, str):
        raise ValueError(INVALID)

    root = []
    current = root
    current_length = 0
    # Mỗi phần tử lưu: danh sách cha, số lần lặp, độ dài đã có của cha.
    frames = []
    index = 0

    while index < len(commands):
        char = commands[index]

        if char in MOVES:
            current.append(char)
            if stats is not None:
                stats["ast_refs"] += 1
            current_length += 1
            index += 1

        elif "0" <= char <= "9":
            number_start = index
            while index < len(commands) and "0" <= commands[index] <= "9":
                index += 1

            repeat = _read_repeat_value(commands, number_start, index)

            if repeat <= 0 or index >= len(commands) or commands[index] != "[":
                raise ValueError(INVALID)

            frames.append((current, repeat, current_length))
            current = []
            current_length = 0
            index += 1  # Bỏ qua dấu '['.

        elif char == "]":
            if not frames:
                raise ValueError(INVALID)

            parent, repeat, parent_length = frames.pop()
            child = current
            child_length = current_length
            parent.append((repeat, child, child_length))
            if stats is not None:
                stats["ast_refs"] += 1
            current = parent
            current_length = parent_length + repeat * child_length
            index += 1

        else:
            # '[' không thể xuất hiện độc lập; ký tự lạ cũng bị từ chối.
            raise ValueError(INVALID)

    if frames:
        raise ValueError(INVALID)  # Còn ngoặc mở chưa được đóng.

    return root, current_length


def _render_tree_v2(root, max_chars=None, stats=None):
    """Duyệt cây không đệ quy, O((d+1)*m) thời gian, O(m + d) bộ nhớ.
    max_chars giới hạn số ký tự được tạo ở đầu kết quả.
    """
    output = []
    # Frame: (danh sách nút, vị trí kế tiếp, số lượt lặp còn lại).
    stack = [(root, 0, 1)]

    while stack and (max_chars is None or len(output) < max_chars):
        sequence, position, remaining = stack[-1]

        if position >= len(sequence):
            remaining -= 1
            if remaining > 0:
                stack[-1] = (sequence, 0, remaining)
            else:
                stack.pop()
            continue

        node = sequence[position]
        stack[-1] = (sequence, position + 1, remaining)

        if isinstance(node, str):
            output.append(node)
            if stats is not None:
                stats["output_refs"] += 1
        else:
            repeat, children, child_length = node
            # child_length = 0 giúp bỏ qua ngay cả nhóm rỗng lồng nhau.
            if repeat > 0 and child_length > 0:
                stack.append((children, 0, repeat))

    return "".join(output)


def _decode_v2_impl(commands, stats=None):
    """Tạo cây O(n), duyệt O((d+1)*m); bộ nhớ phụ O(n + m + d)."""
    tree, _ = _parse_tree_v2(commands, stats)
    return _render_tree_v2(tree, stats=stats)


def decode_v2(commands):
    """Giải pháp lặp: tạo cây cú pháp rồi duyệt bằng stack, không gọi đệ quy.
    Thời gian O(n + (d+1)*m), bộ nhớ phụ O(n + m + d), với n là chuỗi nén,
    m là chuỗi giải nén và d là độ sâu; không bị giới hạn call stack Python.
    """
    return _decode_v2_impl(commands)


def route_message(commands):
    """Dùng parser/stack của giải pháp 2; chỉ tạo 12 ký tự đầu.
    Thời gian O(n + 12*(d+1)) và bộ nhớ phụ O(n + d + 12), ngoài số nguyên
    độ dài; bảng điều khiển không cần tạo toàn bộ chuỗi giải nén dài.
    """
    try:
        tree, total_length = _parse_tree_v2(commands)
        prefix = _render_tree_v2(tree, max_chars=12)
    except ValueError:
        return f"Từ chối: {INVALID}"

    suffix = "..." if total_length > 12 else ""
    return f"{total_length} bước: {prefix}{suffix}"


if __name__ == "__main__":
    for cmd in ("3[R]U", "2[L3[R]]D", "10[U]", "R2[]L", "3[R", "2]R", "0[R]", "2[x]"):
        print(f"{cmd!r:12} -> {route_message(cmd)}")
    print("Lồng 3.000 tầng:", route_message("1[" * 3000 + "R" + "]" * 3000))
