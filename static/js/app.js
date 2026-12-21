("use strict");

window.EstudosApp = (() => {
    function el(tag, options = {}, children = []) {
        const node = document.createElement(tag);
        if (options.className) node.className = options.className;
        if (options.text !== undefined && options.text !== null) node.textContent = String(options.text);
        if (options.attrs) {
            for (const [k, v] of Object.entries(options.attrs)) {
                if (v !== undefined && v !== null) {
                    node.setAttribute(k, String(v));
                }
            }
        }
        if (options.on) {
            for (const [evt, handler] of Object.entries(options.on)) {
                node.addEventListener(evt, handler);
            }
        }
        for (const child of children) {
            if (child !== null && child !== undefined) {
                node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
            }
        }
        return node;
    }

    function clearElement(node) {
        if (node) node.replaceChildren();
    }

    function setFieldError(inputEl, errorEl, message) {
        if (errorEl) errorEl.textContent = message || "";
        if (inputEl) {
            inputEl.setAttribute("aria-invalid", message ? "true" : "false");
        }
    }

    function clearFieldError(inputEl, errorEl) {
        setFieldError(inputEl, errorEl, "");
    }

    function showBanner(containerEl, message, type = "info") {
        if (!containerEl) return;
        clearElement(containerEl);
        if (!message) return;

        const banner = el("div", {
            className: `alert-banner alert-banner--${type}`,
            attrs: { role: type === "error" ? "alert" : "status" }
        }, [
            el("span", { text: message })
        ]);

        containerEl.appendChild(banner);
    }

    function setButtonLoading(btn, isLoading, loadingText, defaultText) {
        if (!btn) return;
        btn.disabled = Boolean(isLoading);
        btn.setAttribute("aria-busy", isLoading ? "true" : "false");
        btn.textContent = isLoading ? loadingText : defaultText;
    }

    async function apiFetch(url, options = {}, config = {}) {
        const { redirectOn401 = true } = config;
        const fetchOpts = {
            credentials: "same-origin",
            ...options,
            headers: {
                ...(options.body ? { "Content-Type": "application/json" } : {}),
                ...(options.headers || {})
            }
        };

        let res;
        try {
            res = await fetch(url, fetchOpts);
        } catch (_err) {
            return {
                ok: false,
                status: 0,
                data: null,
                error: "Não foi possível conectar ao servidor. Verifique sua conexão com a internet e tente novamente."
            };
        }

        if (res.status === 401 && redirectOn401) {
            window.location.href = "/login?motivo=sessao_expirada";
            return { ok: false, status: 401, data: null, error: "Sessão expirada. Faça login novamente." };
        }

        let data = null;
        const contentType = res.headers.get("content-type") || "";
        if (contentType.includes("application/json")) {
            try {
                data = await res.json();
            } catch (_err) {
                data = null;
            }
        } else {
            try {
                const text = await res.text();
                if (text && text.trim().startsWith("{")) {
                    data = JSON.parse(text);
                }
            } catch (_err) {
                data = null;
            }
        }

        if (!res.ok) {
            const fallbackMsg = res.status >= 500
                ? "Ocorreu um erro interno no servidor. Tente novamente em instantes."
                : "Não foi possível concluir a solicitação.";
            const error = (data && (data.erro || data.error || data.message || data.mensagem)) || fallbackMsg;
            return { ok: false, status: res.status, data, error };
        }

        return { ok: true, status: res.status, data, error: null };
    }

    async function logout(btn) {
        if (btn) setButtonLoading(btn, true, "Saindo...", "Sair");
        const res = await apiFetch("/api/logout", { method: "POST" }, { redirectOn401: false });
        if (res.ok) {
            window.location.href = "/login";
            return;
        }
        if (res.status === 404 || res.status === 405) {
            window.location.href = "/sair";
            return;
        }
        window.location.href = "/sair";
    }

    function parseCronograma(raw) {
        if (!raw) return null;
        if (typeof raw === "object") return raw;
        if (typeof raw === "string") {
            const trimmed = raw.trim();
            if (trimmed.startsWith("{")) {
                try {
                    const parsed = JSON.parse(trimmed);
                    if (parsed && typeof parsed === "object") return parsed;
                } catch (_err) {
                    return trimmed;
                }
            }
            return raw;
        }
        return String(raw);
    }

    function carregarChecklist(planoId) {
        if (!planoId) return {};
        try {
            const raw = localStorage.getItem(`checklist-plano-${planoId}`);
            return raw ? (JSON.parse(raw) || {}) : {};
        } catch (_err) {
            return {};
        }
    }

    function salvarChecklist(planoId, state) {
        if (!planoId) return;
        try {
            localStorage.setItem(`checklist-plano-${planoId}`, JSON.stringify(state));
        } catch (_err) {
            // O checklist continua funcional na sessao mesmo sem armazenamento.
        }
    }

    function renderCronograma(containerEl, rawCronograma, planoId = null) {
        clearElement(containerEl);
        const parsed = parseCronograma(rawCronograma);

        if (!parsed) {
            containerEl.appendChild(el("p", { className: "form-hint", text: "Nenhum conteúdo de cronograma disponível." }));
            return;
        }

        if (typeof parsed === "object" && Array.isArray(parsed.blocos)) {
            const wrapper = el("div", { className: "plan-structured" });

            if (parsed.titulo) {
                wrapper.appendChild(el("h4", { className: "plan-title", text: parsed.titulo }));
            }

            if (parsed.resumo) {
                wrapper.appendChild(
                    el("div", { className: "plan-summary-box" }, [
                        el("p", { text: parsed.resumo })
                    ])
                );
            }

            if (parsed.blocos.length > 0) {
                const checklist = carregarChecklist(planoId);
                const grid = el("div", { className: "blocks-grid" });
                let blocoIndex = 0;
                for (const bloco of parsed.blocos) {
                    const card = el("article", { className: "block-card" });
                    const header = el("div", { className: "block-card-header" });
                    header.appendChild(el("span", { className: "block-day", text: bloco.dia || "Sessão" }));

                    if (bloco.minutos !== undefined && bloco.minutos !== null && bloco.minutos !== "") {
                        header.appendChild(el("span", { className: "badge badge-brand", text: `${bloco.minutos} min` }));
                    }
                    card.appendChild(header);

                    if (bloco.tema) {
                        card.appendChild(el("h5", { className: "block-theme", text: bloco.tema }));
                    }

                    if (bloco.tecnica_estudo) {
                        card.appendChild(el("p", {
                            className: "block-technique",
                            text: `Técnica: ${bloco.tecnica_estudo}`
                        }));
                    }

                    if (Array.isArray(bloco.atividades) && bloco.atividades.length > 0) {
                        const ul = el("ul", { className: "block-activities checklist-list" });
                        let atividadeIndex = 0;
                        for (const ativ of bloco.atividades) {
                            const key = `${blocoIndex}-${atividadeIndex}`;
                            const li = el("li", { className: "checklist-item" });
                            const checkbox = el("input", { attrs: { type: "checkbox" } });
                            checkbox.checked = checklist[key] === true;
                            checkbox.addEventListener("change", () => {
                                checklist[key] = checkbox.checked;
                                salvarChecklist(planoId, checklist);
                            });
                            li.appendChild(el("label", {}, [
                                checkbox,
                                el("span", { text: ativ })
                            ]));
                            ul.appendChild(li);
                            atividadeIndex += 1;
                        }
                        card.appendChild(ul);
                    }
                    blocoIndex += 1;

                    grid.appendChild(card);
                }
                wrapper.appendChild(grid);
            }
            containerEl.appendChild(wrapper);
            return;
        }

        const fallbackText = typeof parsed === "string" ? parsed : JSON.stringify(parsed, null, 2);
        containerEl.appendChild(el("pre", { className: "plan-fallback-text", text: fallbackText }));
    }

    function confirmAction({ title, message, confirmLabel = "Confirmar" }) {
        return new Promise((resolve) => {
            const dialog = document.getElementById("confirmDialog");
            const titleEl = document.getElementById("confirmDialogTitle");
            const descEl = document.getElementById("confirmDialogDesc");
            const cancelBtn = document.getElementById("confirmCancelBtn");
            const okBtn = document.getElementById("confirmOkBtn");
            const previousFocus = document.activeElement;

            if (!dialog || typeof dialog.showModal !== "function") {
                resolve(false);
                return;
            }

            titleEl.textContent = title || "Confirmar ação";
            descEl.textContent = message || "";
            okBtn.textContent = confirmLabel;

            const cleanup = (result) => {
                cancelBtn.removeEventListener("click", onCancel);
                okBtn.removeEventListener("click", onOk);
                dialog.removeEventListener("cancel", onDialogCancel);
                if (dialog.open) dialog.close();
                if (previousFocus && typeof previousFocus.focus === "function") {
                    previousFocus.focus();
                }
                resolve(result);
            };

            const onCancel = () => cleanup(false);
            const onOk = () => cleanup(true);
            const onDialogCancel = (e) => {
                e.preventDefault();
                cleanup(false);
            };

            cancelBtn.addEventListener("click", onCancel);
            okBtn.addEventListener("click", onOk);
            dialog.addEventListener("cancel", onDialogCancel);

            dialog.showModal();
            cancelBtn.focus();
        });
    }

    function bindLogoutButtons() {
        document.querySelectorAll("[data-logout-btn]").forEach((btn) => {
            btn.addEventListener("click", () => logout(btn));
        });
    }

    document.addEventListener("DOMContentLoaded", bindLogoutButtons);

    return {
        el,
        clearElement,
        setFieldError,
        clearFieldError,
        showBanner,
        setButtonLoading,
        apiFetch,
        logout,
        renderCronograma,
        confirmAction
    };
})();
