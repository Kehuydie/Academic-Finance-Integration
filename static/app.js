const $ = (s) => document.querySelector(s);
let me = null,
  page = "dashboard";
const menus = {
  admin: [
    ["dashboard", "Dashboard"],
    ["finance-dashboard", "Tổng quan tài chính"],
    ["users", "Tài khoản"],
    ["students", "Sinh viên"],
    ["courses", "Học phần"],
    ["registrations", "Đăng ký"],
    ["xml", "XML Generator"],
    ["validate", "XSD Validation"],
    ["transform", "XSLT Transformation"],
    ["finance", "Finance / Hóa đơn"],
    ["tests", "Kiểm thử"],
    ["history", "Integration History"],
  ],
  teacher: [
    ["dashboard", "Dashboard"],
    ["courses", "Học phần"],
    ["registrations", "Đăng ký"],
    ["xml", "Tạo XML"],
    ["validate", "XSD Validation"],
    ["transform", "XSLT Transformation"],
    ["history", "Lịch sử"],
  ],
  student: [
    ["dashboard", "Dashboard"],
    ["courses", "Danh sách học phần"],
    ["myregs", "Học phần của tôi"],
    ["myinvoices", "Học phí của tôi"],
    ["payments", "Lịch sử thanh toán"],
    ["notifications", "Thông báo"],
    ["profile", "Thông tin cá nhân"],
  ],
};
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const money = (n) => new Intl.NumberFormat("vi-VN").format(+n || 0) + " ₫";
async function api(url, opt = {}) {
  let r = await fetch(url, {
      ...opt,
      credentials: "same-origin",
      headers: {
        ...(opt.body instanceof FormData
          ? {}
          : { "Content-Type": "application/json" }),
        ...(opt.headers || {}),
      },
    }),
    d = await r.json();
  if (!r.ok) throw Error(d.error || "Có lỗi");
  return d;
}
function notify(m) {
  alert(m);
}
function enter(u) {
  me = u;
  $("#login").classList.add("d-none");
  $("#app").classList.remove("d-none");
  $("#who").innerHTML =
    "<b>" +
    esc(u.full_name) +
    "</b><br><small>" +
    u.role.toUpperCase() +
    "</small>";
  $("#role").textContent = u.role.toUpperCase();
  $("#menu").innerHTML = menus[u.role]
    .map((x) => `<a href="#" data-p="${x[0]}">${x[1]}</a>`)
    .join("");
  $("#menu")
    .querySelectorAll("a")
    .forEach(
      (a) =>
        (a.onclick = (e) => {
          e.preventDefault();
          go(a.dataset.p);
        }),
    );
  go("dashboard");
}
function go(p) {
  page = p;
  $("#title").textContent = (menus[me.role].find((x) => x[0] === p) || [
    p,
    p,
  ])[1];
  $("#menu")
    .querySelectorAll("a")
    .forEach((a) => a.classList.toggle("active", a.dataset.p === p));
  render();
}
$("#loginForm").onsubmit = async (e) => {
  e.preventDefault();
  try {
    let d = await api("/api/login", {
      method: "POST",
      body: JSON.stringify(Object.fromEntries(new FormData(e.target))),
    });
    enter(d.user);
  } catch (x) {
    $("#loginError").textContent = x.message;
  }
};
$("#logout").onclick = async () => {
  await api("/api/logout", { method: "POST" });
  me = null;
  $("#app").classList.add("d-none");
  $("#login").classList.remove("d-none");
};
async function render() {
  try {
    if (page === "dashboard") {
      let d = await api("/api/dashboard");
      $("#content").innerHTML = `<div class="row g-3">${[
        ["Tài khoản", d.users],
        ["Sinh viên", d.students],
        ["Học phần", d.courses],
        ["XML xử lý", d.xml],
        ["Validation PASS", d.pass],
        ["Validation lỗi", d.fail],
      ]
        .map(
          (x) =>
            `<div class="col-md-4"><div class="card stat"><span class="muted">${x[0]}</span><strong>${x[1]}</strong></div></div>`,
        )
        .join(
          "",
        )}</div><div class="card p-4 mt-3"><h5>Quy trình tích hợp</h5><p class="mb-0">Academic XML → XML Parser → Academic XSD → XSLT Transformation → Finance XSD → Finance XML / Hóa đơn</p></div>`;
    }
    if (page === "users") {
      let d = await api("/api/users");
      $("#content").innerHTML =
        `<div class="d-flex justify-content-between mb-3"><span>Quản lý tài khoản và vai trò</span><button class="btn btn-primary" onclick="userForm()">+ Tạo tài khoản</button></div><div class="card p-3"><table class="table"><thead><tr><th>Username</th><th>Họ tên</th><th>Email</th><th>Role</th><th>Trạng thái</th><th></th></tr></thead><tbody>${d.items.map((u) => `<tr><td>${esc(u.username)}</td><td>${esc(u.name || "")}</td><td>${esc(u.email)}</td><td>${u.role}</td><td>${u.active ? "Hoạt động" : "Khóa"}</td><td><button class="btn btn-sm btn-outline-danger" onclick="toggleUser(${u.id})">Khóa/Mở</button></td></tr>`).join("")}</tbody></table></div>`;
    }
    // =========================================
    // FINANCE DASHBOARD - ADMIN
    // =========================================

    if (page === "finance-dashboard") {
      const d = await api("/api/dashboard/finance");

      const s = d.summary;
      const semesters = d.by_semester || [];
      const payments = d.recent_payments || [];

      const maxSemester = Math.max(
        1,
        ...semesters.map((x) => Number(x.total || 0)),
      );

      $("#content").innerHTML = `
        <!-- SUMMARY CARDS -->
        <div class="row g-3 mb-4">

        <div class="col-md-3">
            <div class="card stat h-100">
            <span class="muted">Tổng học phí</span>
            <strong>${money(s.total_invoice)}</strong>
            <small class="text-muted">
                ${s.invoice_count} hóa đơn
            </small>
            </div>
        </div>

        <div class="col-md-3">
            <div class="card stat h-100">
            <span class="muted">Đã thu</span>
            <strong class="text-success">
                ${money(s.total_paid)}
            </strong>
            <small class="text-muted">
                ${s.paid_count} hóa đơn đã hoàn tất
            </small>
            </div>
        </div>

        <div class="col-md-3">
            <div class="card stat h-100">
            <span class="muted">Công nợ còn lại</span>
            <strong class="text-danger">
                ${money(s.total_remaining)}
            </strong>
            <small class="text-muted">
                ${s.partial_count + s.unpaid_count} hóa đơn còn nợ
            </small>
            </div>
        </div>

        <div class="col-md-3">
            <div class="card stat h-100">
            <span class="muted">Tỷ lệ thu học phí</span>
            <strong class="text-primary">
                ${s.collection_rate}%
            </strong>
            <div class="progress mt-2" style="height:8px">
                <div
                class="progress-bar bg-primary"
                style="width:${Math.min(s.collection_rate, 100)}%">
                </div>
            </div>
            </div>
        </div>

        </div>

        <!-- INVOICE STATUS -->
        <div class="row g-3 mb-4">

        <div class="col-md-4">
            <div class="card p-3">
            <span class="text-muted">Đã thanh toán</span>
            <h3 class="text-success mb-0">${s.paid_count}</h3>
            </div>
        </div>

        <div class="col-md-4">
            <div class="card p-3">
            <span class="text-muted">Thanh toán một phần</span>
            <h3 class="text-warning mb-0">${s.partial_count}</h3>
            </div>
        </div>

        <div class="col-md-4">
            <div class="card p-3">
            <span class="text-muted">Chưa thanh toán</span>
            <h3 class="text-danger mb-0">${s.unpaid_count}</h3>
            </div>
        </div>

        </div>

        <!-- SEMESTER STATISTICS -->
        <div class="card p-4 mb-4">
        <h5 class="mb-3">Thống kê học phí theo học kỳ</h5>

        ${
          semesters.length
            ? semesters
                .map((item) => {
                  const width = (Number(item.total || 0) / maxSemester) * 100;

                  const paidWidth =
                    item.total > 0
                      ? (Number(item.paid || 0) / Number(item.total)) * 100
                      : 0;

                  return `
                    <div class="mb-4">

                    <div class="d-flex justify-content-between mb-2">
                        <b>${esc(item.semester)}</b>
                        <b>${money(item.total)}</b>
                    </div>

                    <div
                        class="progress"
                        style="height:18px"
                        title="Tỷ lệ đã thu: ${paidWidth.toFixed(1)}%">
                        <div
                        class="progress-bar bg-success"
                        style="width:${Math.min(paidWidth, 100)}%">
                        </div>
                    </div>

                    <div class="d-flex justify-content-between mt-2">
                        <small class="text-success">
                        Đã thu: ${money(item.paid)}
                        </small>

                        <small class="text-danger">
                        Còn nợ: ${money(item.remaining)}
                        </small>
                    </div>

                    </div>
                `;
                })
                .join("")
            : `<p class="text-muted mb-0">
                Chưa có dữ liệu hóa đơn.
                </p>`
        }

        <div class="small text-muted">
            <span class="badge bg-success">&nbsp;</span>
            Phần màu xanh thể hiện tỷ lệ học phí đã thu.
        </div>
        </div>

        <!-- RECENT PAYMENTS -->
        <div class="card p-3">
        <div class="d-flex justify-content-between align-items-center mb-3">
            <h5 class="mb-0">10 giao dịch gần đây</h5>
            <span class="badge bg-primary">
            ${payments.length} giao dịch
            </span>
        </div>

        <div class="table-responsive">
            <table class="table table-hover align-middle">
            <thead>
                <tr>
                <th>Mã giao dịch</th>
                <th>Sinh viên</th>
                <th>Hóa đơn</th>
                <th>Học kỳ</th>
                <th>Số tiền</th>
                <th>Phương thức</th>
                <th>Thời gian</th>
                <th>Trạng thái</th>
                </tr>
            </thead>

            <tbody>
                ${
                  payments.length
                    ? payments
                        .map(
                          (p) => `
                    <tr>
                        <td>
                        <b>${esc(p.transaction_code)}</b>
                        </td>
                        <td>
                        ${esc(p.student_name)}
                        <br>
                        <small class="text-muted">
                            ${esc(p.student_code)}
                        </small>
                        </td>
                        <td>${esc(p.invoice_id)}</td>
                        <td>${esc(p.semester)}</td>
                        <td class="text-success fw-bold">
                        ${money(p.amount)}
                        </td>
                        <td>${esc(p.method)}</td>
                        <td>${esc(p.paid_at)}</td>
                        <td>
                        <span class="badge bg-success">
                            ${esc(p.status)}
                        </span>
                        </td>
                    </tr>
                    `,
                        )
                        .join("")
                    : `
                    <tr>
                        <td colspan="8" class="text-center text-muted py-4">
                        Chưa có giao dịch thanh toán.
                        </td>
                    </tr>
                    `
                }
            </tbody>
            </table>
        </div>
        </div>
    `;
    }
    if (page === "students") {
      let d = await api("/api/students");
      table(
        "Danh sách sinh viên",
        ["Mã SV", "Họ tên", "Email", "Ngành"],
        d.items.map((s) => [s.code, s.name, s.email, s.major]),
      );
    }
    if (page === "courses") {
      let d = await api("/api/courses");
      $("#content").innerHTML =
        `<div class="card p-3"><h5>Danh sách học phần</h5><table class="table"><thead><tr><th>Mã</th><th>Tên học phần</th><th>Tín chỉ</th><th>Đơn giá</th><th>Trạng thái</th><th></th></tr></thead><tbody>${d.items.map((c) => `<tr><td>${esc(c.code)}</td><td>${esc(c.name)}</td><td>${c.credits}</td><td>${money(c.price)}</td><td>${c.open ? "Đang mở" : "Đã đóng"}</td><td>${me.role === "student" ? `<button class="btn btn-sm btn-primary" onclick="registerCourse(${c.id})">Đăng ký</button>` : ""}</td></tr>`).join("")}</tbody></table></div>`;
    }
    if (page === "registrations" || page === "myregs") {
      let d = await api(
        "/api/registrations" + (page === "myregs" ? "/mine" : ""),
      );
      table(
        "Danh sách đăng ký",
        [
          "Mã đăng ký",
          "Sinh viên",
          "Học phần",
          "Tín chỉ",
          "Học phí",
          "Trạng thái",
        ],
        d.items.map((r) => [
          r.code,
          r.student,
          r.course,
          r.credits,
          money(r.amount),
          r.status +
            (r.status === "PENDING" && me.role !== "student"
              ? ` <button class="btn btn-sm btn-success" onclick="approve(${r.id})">Duyệt</button>`
              : ""),
        ]),
      );
    }
    if (page === "xml") {
      $("#content").innerHTML =
        `<div class="card p-4"><h5>Academic XML Generator</h5><p class="muted">Sinh viên tạo XML từ đăng ký của mình. Giáo viên/Admin tạo XML demo.</p><button class="btn btn-primary" onclick="generateXml()">Tạo XML</button><div id="out" class="mt-3"></div></div>`;
    }
    if (page === "validate") {
      $("#content").innerHTML =
        `<div class="card p-4"><h5>XSD Validation</h5><div class="row"><div class="col-md-4"><select id="schema" class="form-select"><option value="academic">Academic XSD</option><option value="finance">Finance XSD</option></select></div><div class="col-md-8"><input type="file" id="file" class="form-control" accept=".xml"></div></div><button class="btn btn-primary mt-3" onclick="validateXml()">Validate</button><div id="result" class="mt-3"></div></div>`;
    }
    if (page === "transform") {
      $("#content").innerHTML =
        `<div class="card p-4"><h5>XSLT Transformation</h5><p>Academic XML → Finance XML. Hệ thống kiểm tra XSD nguồn và đích.</p><input type="file" id="file" class="form-control" accept=".xml"><button class="btn btn-primary mt-3" onclick="transformXml()">Transform</button><div id="result" class="mt-3"></div></div>`;
    }
    if (page === "finance" || page === "myinvoices") {
      let d = await api(
        "/api/invoices" + (page === "myinvoices" ? "/mine" : ""),
      );

      // Giao diện dành cho sinh viên
      if (page === "myinvoices") {
        $("#content").innerHTML = `
        <div class="row g-3 mb-4">
            <div class="col-md-4">
            <div class="card stat">
                <span class="muted">Tổng học phí</span>
                <strong id="totalInvoice">0 ₫</strong>
            </div>
            </div>
            <div class="col-md-4">
            <div class="card stat">
                <span class="muted">Đã thanh toán</span>
                <strong class="text-success" id="paidInvoice">0 ₫</strong>
            </div>
            </div>
            <div class="col-md-4">
            <div class="card stat">
                <span class="muted">Còn phải thanh toán</span>
                <strong class="text-danger" id="remainingInvoice">0 ₫</strong>
            </div>
            </div>
        </div>

        <div class="card p-3">
            <h5 class="mb-3">Danh sách hóa đơn học phí</h5>
            <div class="table-responsive">
            <table class="table align-middle">
                <thead>
                <tr>
                    <th>Mã hóa đơn</th>
                    <th>Học kỳ</th>
                    <th>Tổng tiền</th>
                    <th>Đã đóng</th>
                    <th>Còn nợ</th>
                    <th>Trạng thái</th>
                    <th>Thao tác</th>
                </tr>
                </thead>
                <tbody id="invoiceRows"></tbody>
            </table>
            </div>
        </div>
        `;

        let total = 0;
        let paid = 0;
        let remaining = 0;

        const invoices = await Promise.all(
          d.items.map(async (invoice) => {
            const detail = await api(`/api/invoices/${invoice.id}`);
            return {
              ...invoice,
              payment: detail.payment_summary,
            };
          }),
        );

        invoices.forEach((invoice) => {
          total += Number(invoice.payment.total || 0);
          paid += Number(invoice.payment.paid || 0);
          remaining += Number(invoice.payment.remaining || 0);
        });

        $("#totalInvoice").textContent = money(total);
        $("#paidInvoice").textContent = money(paid);
        $("#remainingInvoice").textContent = money(remaining);

        $("#invoiceRows").innerHTML = invoices
          .map((invoice) => {
            const p = invoice.payment;
            const status = p.status || "UNPAID";

            const statusLabel = {
              PAID: '<span class="badge bg-success">Đã thanh toán</span>',
              PARTIAL:
                '<span class="badge bg-warning text-dark">Thanh toán một phần</span>',
              UNPAID: '<span class="badge bg-danger">Chưa thanh toán</span>',
            };

            return `
            <tr>
            <td><b>${esc(invoice.invoice_id)}</b></td>
            <td>${esc(invoice.semester)}</td>
            <td>${money(p.total)}</td>
            <td class="text-success">${money(p.paid)}</td>
            <td class="text-danger">${money(p.remaining)}</td>
            <td>${statusLabel[status] || esc(status)}</td>
            <td>
                ${
                  p.remaining > 0
                    ? `<button class="btn btn-sm btn-primary"
                        onclick="paymentForm(${invoice.id}, ${p.remaining})">
                        Thanh toán
                    </button>`
                    : '<span class="text-success">Hoàn tất</span>'
                }
            </td>
            </tr>
        `;
          })
          .join("");

        if (invoices.length === 0) {
          $("#invoiceRows").innerHTML =
            '<tr><td colspan="7" class="text-center text-muted">Chưa có hóa đơn học phí</td></tr>';
        }
      } else {
        // Giữ giao diện quản lý hóa đơn của Admin
        table(
          "Hóa đơn học phí",
          [
            "Mã hóa đơn",
            "Mã SV",
            "Sinh viên",
            "Học kỳ",
            "Tổng tiền",
            "Trạng thái",
          ],
          d.items.map((i) => [
            i.invoice_id,
            i.student_code,
            i.name,
            i.semester,
            money(i.total),
            i.status,
          ]),
        );
      }
    }
    if (page === "tests") {
      $("#content").innerHTML =
        `<div class="card p-4"><h5>Kiểm thử XML</h5><p>Chạy 5 ca kiểm thử XML hợp lệ/không hợp lệ.</p><button class="btn btn-primary" onclick="runTests()">Chạy test</button><div id="result" class="mt-3"></div></div>`;
    }

    if (page === "payments") {
      let d = await api("/api/invoices/mine/payments");

      const items = d.items || [];

      $("#content").innerHTML = `
        <div class="card p-3">
        <div class="d-flex justify-content-between align-items-center mb-3">
            <h5 class="mb-0">Lịch sử giao dịch</h5>
            <span class="badge bg-primary">${items.length} giao dịch</span>
        </div>

        <div class="table-responsive">
            <table class="table table-hover align-middle">
            <thead>
                <tr>
                <th>Mã thanh toán</th>
                <th>Mã giao dịch</th>
                <th>Hóa đơn</th>
                <th>Số tiền</th>
                <th>Phương thức</th>
                <th>Thời gian</th>
                <th>Trạng thái</th>
                </tr>
            </thead>

            <tbody>
                ${
                  items.length
                    ? items
                        .map(
                          (p) => `
                    <tr>
                        <td><b>${esc(p.payment_code)}</b></td>
                        <td>${esc(p.transaction_code)}</td>
                        <td>${esc(p.invoice_id)}</td>
                        <td class="text-success fw-bold">
                        ${money(p.amount)}
                        </td>
                        <td>${esc(p.method)}</td>
                        <td>${esc(p.paid_at)}</td>
                        <td>
                        <span class="badge bg-success">
                            ${esc(p.status)}
                        </span>
                        </td>
                    </tr>
                    `,
                        )
                        .join("")
                    : `<tr>
                        <td colspan="7" class="text-center text-muted py-4">
                        Chưa có giao dịch thanh toán.
                        </td>
                    </tr>`
                }
            </tbody>
            </table>
        </div>
        </div>
    `;
    }

    if (page === "notifications") {
      let d = await api("/api/notifications");

      const items = d.items || [];

      $("#content").innerHTML = `
        <div class="card p-3">
        <div class="d-flex justify-content-between align-items-center mb-3">
            <div>
            <h5 class="mb-1">Thông báo</h5>
            <small class="text-muted">
                ${d.unread || 0} thông báo chưa đọc
            </small>
            </div>

            <button
            class="btn btn-outline-primary btn-sm"
            onclick="readAllNotifications()"
            ${Number(d.unread || 0) === 0 ? "disabled" : ""}>
            Đánh dấu tất cả đã đọc
            </button>
        </div>

        ${
          items.length
            ? items
                .map(
                  (n) => `
                <div class="border rounded p-3 mb-3
                ${n.is_read ? "bg-light" : "border-primary"}">

                <div class="d-flex justify-content-between flex-wrap gap-2">
                    <div>
                    <b>${esc(n.title)}</b>

                    ${
                      !n.is_read
                        ? `<span class="badge bg-primary ms-2">Mới</span>`
                        : ""
                    }
                    </div>

                    <small class="text-muted">
                    ${esc(n.created_at)}
                    </small>
                </div>

                <p class="mt-2 mb-2">${esc(n.message)}</p>

                ${
                  !n.is_read
                    ? `<button
                        class="btn btn-sm btn-outline-secondary"
                        onclick="readNotification(${n.id})">
                        Đánh dấu đã đọc
                        </button>`
                    : `<small class="text-success">Đã đọc</small>`
                }
                </div>
            `,
                )
                .join("")
            : `<div class="text-center text-muted py-5">
                <h6>Chưa có thông báo</h6>
                <p class="mb-0">Các thông báo mới sẽ xuất hiện tại đây.</p>
                </div>`
        }
        </div>
    `;
    }
    if (page === "history") {
      let d = await api("/api/history");
      table(
        "Integration History",
        [
          "Thời gian",
          "Người dùng",
          "Hành động",
          "File",
          "Trạng thái",
          "Thông báo",
        ],
        d.items.map((x) => [
          x.time,
          x.username,
          x.action,
          x.file,
          x.status,
          x.message,
        ]),
      );
    }
    if (page === "profile") {
      let d = await api("/api/me");
      $("#content").innerHTML =
        `<div class="card p-4" style="max-width:600px"><h5>Thông tin cá nhân</h5><p><b>Tài khoản:</b> ${esc(d.username)}</p><p><b>Họ tên:</b> ${esc(d.name)}</p><p><b>Email:</b> ${esc(d.email)}</p><form id="pw"><input class="form-control mb-2" name="old" type="password" placeholder="Mật khẩu cũ" required><input class="form-control mb-2" name="new" type="password" placeholder="Mật khẩu mới (8 ký tự)" required><button class="btn btn-primary">Đổi mật khẩu</button></form></div>`;
      $("#pw").onsubmit = async (e) => {
        e.preventDefault();
        try {
          await api("/api/password", {
            method: "POST",
            body: JSON.stringify(Object.fromEntries(new FormData(e.target))),
          });
          notify("Đã đổi mật khẩu");
        } catch (x) {
          notify(x.message);
        }
      };
    }
  } catch (e) {
    $("#content").innerHTML =
      `<div class="alert alert-danger">${esc(e.message)}</div>`;
  }
}
function table(title, heads, rows) {
  $("#content").innerHTML =
    `<div class="card p-3"><h5>${title}</h5><div class="table-responsive"><table class="table"><thead><tr>${heads.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((v) => `<td>${v}</td>`).join("")}</tr>`).join("")}</tbody></table></div></div>`;
}
async function paymentForm(invoiceId, remaining) {
  modal(`
    <div class="modal-header">
      <h5 class="modal-title">Thanh toán học phí</h5>
      <button type="button" class="btn-close"
        data-bs-dismiss="modal"></button>
    </div>

    <form id="paymentForm" class="modal-body">
      <div class="alert alert-info">
        Số tiền còn phải thanh toán:
        <strong>${money(remaining)}</strong>
      </div>

      <label class="form-label">Số tiền thanh toán (VND)</label>
      <input
        class="form-control mb-3"
        type="number"
        name="amount"
        min="1"
        max="${remaining}"
        value="${remaining}"
        required
      >

      <label class="form-label">Phương thức thanh toán</label>
      <select class="form-select mb-3" name="method" required>
        <option value="BANK_TRANSFER">Chuyển khoản ngân hàng</option>
        <option value="E_WALLET">Ví điện tử</option>
        <option value="CASH">Tiền mặt</option>
      </select>

      <div class="alert alert-warning small">
        Đây là chức năng mô phỏng thanh toán trong hệ thống thực hành.
        Không thực hiện giao dịch ngân hàng thật.
      </div>

      <button type="submit" class="btn btn-primary w-100">
        Xác nhận thanh toán
      </button>
    </form>
  `);

  $("#paymentForm").onsubmit = async (e) => {
    e.preventDefault();

    const form = Object.fromEntries(new FormData(e.target));
    const amount = Number(form.amount);

    if (!Number.isFinite(amount) || amount <= 0 || amount > remaining) {
      return notify("Số tiền thanh toán không hợp lệ");
    }

    const submitButton = e.target.querySelector('button[type="submit"]');

    submitButton.disabled = true;
    submitButton.textContent = "Đang xử lý...";

    try {
      const result = await api(`/api/invoices/${invoiceId}/pay`, {
        method: "POST",
        body: JSON.stringify({
          amount,
          method: form.method,
        }),
      });

      bootstrap.Modal.getInstance($("#modal")).hide();

      modal(`
        <div class="modal-body text-center p-4">
          <div class="text-success mb-3">
            <span style="font-size:48px">✓</span>
          </div>

          <h4 class="text-success">Thanh toán thành công!</h4>

          <p class="mt-3 mb-1">Số tiền đã thanh toán</p>
          <h3>${money(result.payment.amount)}</h3>

          <hr>

          <div class="text-start">
            <p>
              <b>Mã thanh toán:</b><br>
              ${esc(result.payment.payment_code)}
            </p>

            <p>
              <b>Mã giao dịch:</b><br>
              ${esc(result.payment.transaction_code)}
            </p>

            <p>
              <b>Phương thức:</b>
              ${esc(result.payment.method)}
            </p>

            <p>
              <b>Còn phải thanh toán:</b>
              <span class="text-danger">
                ${money(result.invoice.remaining)}
              </span>
            </p>
          </div>

          <button class="btn btn-primary w-100 mt-2"
            onclick="bootstrap.Modal.getInstance($('#modal')).hide(); render();">
            Hoàn tất
          </button>
        </div>
      `);
    } catch (error) {
      notify(error.message);
      submitButton.disabled = false;
      submitButton.textContent = "Xác nhận thanh toán";
    }
  };
}
function userForm() {
  modal(
    `<h5 class="p-3">Tạo tài khoản</h5><form id="uf" class="p-3"><input class="form-control mb-2" name="username" placeholder="Username" required><input class="form-control mb-2" name="name" placeholder="Họ tên" required><input class="form-control mb-2" name="email" placeholder="Email"><select class="form-select mb-2" name="role"><option value="student">Sinh viên</option><option value="teacher">Giáo viên</option><option value="admin">Admin</option></select><input class="form-control mb-3" name="password" type="password" placeholder="Mật khẩu tối thiểu 8 ký tự" required><button class="btn btn-primary">Lưu</button></form>`,
  );
  $("#uf").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await api("/api/users", {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(new FormData(e.target))),
      });
      bootstrap.Modal.getInstance($("#modal")).hide();
      render();
    } catch (x) {
      notify(x.message);
    }
  };
}
async function readNotification(id) {
  try {
    await api(`/api/notifications/${id}/read`, {
      method: "POST",
    });

    render();
  } catch (e) {
    notify(e.message);
  }
}

async function readAllNotifications() {
  try {
    await api("/api/notifications/read-all", {
      method: "POST",
    });

    notify("Đã đánh dấu tất cả thông báo đã đọc.");
    render();
  } catch (e) {
    notify(e.message);
  }
}
function modal(html) {
  $("#modalContent").innerHTML = html;
  new bootstrap.Modal($("#modal")).show();
}
async function toggleUser(id) {
  try {
    await api("/api/users/" + id + "/toggle", { method: "POST" });
    render();
  } catch (e) {
    notify(e.message);
  }
}
async function registerCourse(id) {
  try {
    await api("/api/register", {
      method: "POST",
      body: JSON.stringify({ course_id: id }),
    });
    notify("Đăng ký thành công");
  } catch (e) {
    notify(e.message);
  }
}
async function approve(id) {
  try {
    await api("/api/registrations/" + id + "/approve", { method: "POST" });
    render();
    notify("Đã duyệt");
  } catch (e) {
    notify(e.message);
  }
}
async function generateXml() {
  try {
    let d = await api("/api/xml/generate", { method: "POST" });
    $("#out").innerHTML =
      `<button class="btn btn-outline-primary btn-sm mb-2" onclick="download(window.xmlText,'academic.xml')">Tải XML</button><pre class="code"></pre>`;
    $("#out pre").textContent = d.xml;
    window.xmlText = d.xml;
  } catch (e) {
    notify(e.message);
  }
}
async function validateXml() {
  let f = $("#file").files[0];
  if (!f) return notify("Chọn file XML");
  let fd = new FormData();
  fd.append("file", f);
  fd.append("schema", $("#schema").value);
  try {
    let d = await api("/api/xml/validate", { method: "POST", body: fd });
    $("#result").innerHTML =
      `<div class="alert alert-${d.valid ? "success" : "danger"}"><b>${d.valid ? "PASS" : "FAIL"}</b><pre class="mb-0">${esc(d.message)}</pre></div>`;
  } catch (e) {
    notify(e.message);
  }
}
async function transformXml() {
  let f = $("#file").files[0];
  if (!f) return notify("Chọn file XML");
  let fd = new FormData();
  fd.append("file", f);
  try {
    let d = await api("/api/xml/transform", { method: "POST", body: fd });
    $("#result").innerHTML =
      `<div class="alert alert-success">Transformation thành công · Finance XSD PASS · Tổng: ${money(d.total)}</div><button class="btn btn-sm btn-outline-primary mb-2" onclick="download(window.financeText,'finance.xml')">Tải Finance XML</button><pre class="code"></pre>`;
    $("#result pre").textContent = d.xml;
    window.financeText = d.xml;
  } catch (e) {
    $("#result").innerHTML =
      `<div class="alert alert-danger">${esc(e.message)}</div>`;
  }
}

async function runTests() {
  try {
    const d = await api("/api/tests", {
      method: "POST",
    });

    // Tính trực tiếp từ kết quả từng ca kiểm thử
    const items = d.items || [];
    const passCount = items.filter((item) => item.pass === true).length;
    const total = items.length;

    $("#result").innerHTML = `
            <div class="alert alert-${passCount === total ? "success" : "warning"}">
                <b>PASS ${passCount}/${total}</b>
                <span class="ms-2">
                    (${total > 0 ? Math.round((passCount / total) * 100) : 0}%)
                </span>
            </div>

            <div class="table-responsive">
                <table class="table">
                    <thead>
                        <tr>
                            <th>Test case</th>
                            <th>Kết quả thực tế</th>
                            <th>Trạng thái</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items
                          .map(
                            (item) => `
                            <tr>
                                <td>${esc(item.name)}</td>
                                <td>${esc(item.actual)}</td>
                                <td>
                                    <span class="badge bg-${item.pass ? "success" : "danger"}">
                                        ${item.pass ? "PASS" : "FAIL"}
                                    </span>
                                </td>
                            </tr>
                        `,
                          )
                          .join("")}
                    </tbody>
                </table>
            </div>
        `;
  } catch (e) {
    $("#result").innerHTML = `
            <div class="alert alert-danger">
                ${esc(e.message)}
            </div>
        `;
  }
}

function download(txt, name) {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([txt], { type: "application/xml" }));
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
}
(async () => {
  try {
    let u = await api("/api/me");
    enter(u);
  } catch {}
})();
