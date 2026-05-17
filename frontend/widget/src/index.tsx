/**
 * ChatbotForEveryone — Embeddable Widget
 *
 * Usage:
 *   <script src="https://chatbotforeveryone.com/bot.js"></script>
 *   <script>
 *     ChatbotForEveryone.init({
 *       token: 'cfe_xxxxxxxx',
 *       apiUrl: 'https://api.chatbotforeveryone.com',
 *       themeColor: '#2563eb',
 *       position: 'bottom-right',
 *       welcomeMessage: 'Hi! How can I help you today?'
 *     });
 *   </script>
 *
 * Or with data attributes on the script tag:
 *   <script src="..." data-token="cfe_xxx" data-theme-color="#2563eb"></script>
 */

export interface WidgetConfig {
  token: string
  apiUrl?: string
  wsUrl?: string
  themeColor?: string
  position?: 'bottom-right' | 'bottom-left'
  welcomeMessage?: string
  debug?: boolean
}

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  sources?: SourceCitation[]
}

interface SourceCitation {
  text: string
  score: number
  documentName?: string
}

let widgetInstance: ChatbotForEveryoneWidget | null = null

export class ChatbotForEveryoneWidget {
  private config: Required<WidgetConfig>
  private container: HTMLElement | null = null
  private fab: HTMLButtonElement | null = null
  private window: HTMLDivElement | null = null
  private isOpen = false
  private messages: Message[] = []
  private ws: WebSocket | null = null
  private sessionId: string
  private loading = false

  constructor(rawConfig: WidgetConfig) {
    const apiUrl = rawConfig.apiUrl || 'https://api.chatbotforeveryone.com'
    this.config = {
      token: rawConfig.token,
      apiUrl: apiUrl,
      wsUrl: rawConfig.wsUrl || apiUrl.replace(/^http/, 'ws') + '/ws',
      themeColor: rawConfig.themeColor || '#2563eb',
      position: rawConfig.position || 'bottom-right',
      welcomeMessage: rawConfig.welcomeMessage || "Hi! I'm your AI assistant. How can I help you today?",
      debug: rawConfig.debug || false,
    }
    this.sessionId = this.generateSessionId()
    this.mount()
  }

  private generateSessionId(): string {
    return crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(36).slice(2)}`
  }

  private mount() {
    // Create FAB container
    this.container = document.createElement('div')
    this.container.id = 'cfe-widget-root'
    this.container.style.cssText = `
      position: fixed;
      ${this.config.position === 'bottom-left' ? 'left' : 'right'}: 20px;
      bottom: 20px;
      z-index: 99998;
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif;
    `
    document.body.appendChild(this.container)

    // Render
    this.render()
    this.log('ChatbotForEveryone widget mounted', this.config)
  }

  private render() {
    if (!this.container) return
    this.container.innerHTML = ''

    // FAB button
    this.fab = document.createElement('button')
    this.fab.id = 'cfe-fab'
    this.fab.setAttribute('aria-label', 'Open chat')
    this.fab.style.cssText = `
      width: 60px;
      height: 60px;
      border-radius: 50%;
      background: linear-gradient(135deg, ${this.config.themeColor}, ${this.adjustColor(this.config.themeColor, -20)});
      border: none;
      cursor: pointer;
      box-shadow: 0 4px 20px rgba(0,0,0,0.25);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 26px;
      transition: transform 0.2s, box-shadow 0.2s;
      position: relative;
    `
    this.fab.innerHTML = this.isOpen ? this.closeIcon() : this.chatIcon()
    this.fab.onmouseenter = () => { this.fab!.style.transform = 'scale(1.08)' }
    this.fab.onmouseleave = () => { this.fab!.style.transform = 'scale(1)' }
    this.fab.onclick = () => this.toggle()
    this.container.appendChild(this.fab)

    // Chat window
    if (this.isOpen) {
      this.window = document.createElement('div')
      this.window.id = 'cfe-window'
      this.window.style.cssText = `
        position: absolute;
        bottom: 72px;
        ${this.config.position === 'bottom-left' ? 'left' : 'right'}: 0;
        width: 390px;
        max-width: calc(100vw - 40px);
        background: #ffffff;
        border-radius: 16px;
        box-shadow: 0 20px 60px rgba(0,0,0,0.18);
        overflow: hidden;
        display: flex;
        flex-direction: column;
        max-height: 540px;
        animation: cfeSlideUp 0.2s ease;
      `
      this.window.innerHTML = this.renderWindowHTML()
      this.container.appendChild(this.window)

      // Bind events
      this.bindWindowEvents()
    }
  }

  private renderWindowHTML(): string {
    const msgsHtml = this.messages.map(m => this.renderMessage(m)).join('')
    return `
      <!-- Header -->
      <div style="background:linear-gradient(135deg,${this.config.themeColor},${this.adjustColor(this.config.themeColor,-20)});color:#fff;padding:16px 20px;display:flex;justify-content:space-between;align-items:center;">
        <div>
          <div style="font-size:15px;font-weight:700;">ChatbotForEveryone</div>
          <div style="font-size:12px;opacity:0.85;margin-top:2px;">AI Assistant · Powered by RAG</div>
        </div>
        <button id="cfe-close-btn" style="background:none;border:none;color:#fff;cursor:pointer;font-size:20px;padding:4px;line-height:1;" aria-label="Close">✕</button>
      </div>
      <!-- Messages -->
      <div id="cfe-messages" style="flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px;min-height:360px;max-height:400px;">
        ${msgsHtml || `<div style="color:#94a3b8;font-size:14px;text-align:center;padding:40px 20px;">${this.config.welcomeMessage}</div>`}
        ${this.loading ? `<div style="color:#94a3b8;font-size:13px;padding:4px 0;">typing...</div>` : ''}
        <div id="cfe-end"></div>
      </div>
      <!-- Input -->
      <div style="padding:12px 14px;border-top:1px solid #e2e8f0;display:flex;gap:8px;align-items:center;background:#fff;">
        <input id="cfe-input" placeholder="Ask me anything..." autocomplete="off"
          style="flex:1;padding:10px 14px;border:1.5px solid #e2e8f0;border-radius:24px;font-size:14px;outline:none;font-family:inherit;transition:border-color 0.2s;"
          onfocus="this.style.borderColor='${this.config.themeColor}'"
          onblur="this.style.borderColor='#e2e8f0'" />
        <button id="cfe-send-btn"
          style="width:42px;height:42px;border-radius:50%;background:${this.config.themeColor};color:#fff;border:none;cursor:pointer;font-size:16px;display:flex;align-items:center;justify-content:center;transition:opacity 0.2s;flex-shrink:0;">
          ➤
        </button>
      </div>
    `
  }

  private renderMessage(m: Message): string {
    const isUser = m.role === 'user'
    const bg = isUser ? this.config.themeColor : '#f1f5f9'
    const color = isUser ? '#fff' : '#1e293b'
    const align = isUser ? 'flex-end' : 'flex-start'
    const radius = isUser ? '16px 16px 4px 16px' : '16px 16px 16px 4px'
    return `
      <div style="display:flex;justify-content:${align};">
        <div style="max-width:80%;padding:10px 14px;border-radius:${radius};background:${bg};color:${color};font-size:14px;line-height:1.5;word-break:break-word;">
          ${this.escapeHtml(m.content)}
        </div>
      </div>
      ${(m.sources && m.sources.length) ? `
      <div style="display:flex;justify-content:${align};gap:6px;flex-wrap:wrap;">
        ${m.sources.map(s => `<span style="font-size:11px;background:#eef2ff;color:#2563eb;padding:3px 8px;border-radius:10px;">📄 ${this.escapeHtml(s.documentName || 'source')}</span>`).join('')}
      </div>` : ''}
    `
  }

  private bindWindowEvents() {
    const input = document.getElementById('cfe-input') as HTMLInputElement
    const sendBtn = document.getElementById('cfe-send-btn')
    const closeBtn = document.getElementById('cfe-close-btn')
    const messagesEl = document.getElementById('cfe-messages')

    if (input) {
      input.focus()
      input.onkeydown = (e: KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault()
          this.sendMessage()
        }
      }
    }
    if (sendBtn) sendBtn.onclick = () => this.sendMessage()
    if (closeBtn) closeBtn.onclick = () => this.close()
    if (messagesEl) messagesEl.scrollTop = messagesEl.scrollHeight
  }

  private toggle() {
    this.isOpen = !this.isOpen
    this.render()
    if (this.isOpen) {
      this.connectWebSocket()
      // Add welcome message if empty
      if (this.messages.length === 0) {
        this.addMessage({ id: this.generateId(), role: 'assistant', content: this.config.welcomeMessage })
      }
    }
  }

  private close() {
    this.isOpen = false
    this.render()
    this.ws?.close()
  }

  private async connectWebSocket() {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) return
    try {
      this.ws = new WebSocket(`${this.config.wsUrl}/${this.config.token}`)
      this.ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        this.addMessage({
          id: this.generateId(),
          role: 'assistant',
          content: data.response,
          sources: data.sources,
        })
        this.loading = false
        this.render()
        this.scrollToEnd()
      }
      this.ws.onerror = () => {
        // Fall back to REST
        this.ws?.close()
        this.ws = null
      }
    } catch {
      // WebSocket unavailable — will use REST
    }
  }

  private async sendMessage() {
    const input = document.getElementById('cfe-input') as HTMLInputElement
    if (!input || !input.value.trim() || this.loading) return

    const text = input.value.trim()
    input.value = ''
    this.addMessage({ id: this.generateId(), role: 'user', content: text })
    this.loading = true
    this.render()
    this.scrollToEnd()

    try {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify({ message: text, session_id: this.sessionId }))
      } else {
        const res = await fetch(`${this.config.apiUrl}/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-Widget-Token': this.config.token },
          body: JSON.stringify({ message: text, session_id: this.sessionId }),
        })
        if (res.ok) {
          const data = await res.json()
          this.addMessage({
            id: this.generateId(),
            role: 'assistant',
            content: data.response,
            sources: data.sources,
          })
        } else {
          this.addMessage({ id: this.generateId(), role: 'assistant', content: 'Sorry, something went wrong. Please try again.' })
        }
      }
    } catch {
      this.addMessage({ id: this.generateId(), role: 'assistant', content: 'Could not reach the server. Please check your connection and try again.' })
    }
    this.loading = false
    this.render()
    this.scrollToEnd()
  }

  private addMessage(msg: Message) {
    this.messages.push(msg)
  }

  private scrollToEnd() {
    setTimeout(() => {
      const el = document.getElementById('cfe-end')
      el?.scrollIntoView({ behavior: 'smooth' })
    }, 50)
  }

  private generateId(): string {
    return crypto.randomUUID ? crypto.randomUUID() : `msg-${Date.now()}`
  }

  private escapeHtml(s: string): string {
    return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
  }

  private chatIcon(): string {
    return `<svg width="28" height="28" viewBox="0 0 24 24" fill="none"><path d="M21 11.5a8.38 8.38 0 01-.9 3.8 8.5 8.5 0 01-7.6 4.7 8.38 8.38 0 01-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 01-.9-3.8 8.5 8.5 0 014.7-7.6 8.38 8.38 0 013.8-.9h.5a8.48 8.48 0 018 8v.5z" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`
  }

  private closeIcon(): string { return '✕' }

  private adjustColor(hex: string, amount: number): string {
    // Simple lighten/darken
    const num = parseInt(hex.replace('#',''), 16)
    const r = Math.min(255, Math.max(0, (num >> 16) + amount))
    const g = Math.min(255, Math.max(0, ((num >> 8) & 0xff) + amount))
    const b = Math.min(255, Math.max(0, (num & 0xff) + amount))
    return `#${((r << 16) | (g << 8) | b).toString(16).padStart(6,'0')}`
  }

  private log(...args: unknown[]) {
    if (this.config.debug) console.log('[CFE Widget]', ...args)
  }

  public destroy() {
    this.ws?.close()
    this.container?.remove()
    widgetInstance = null
  }

  public updateConfig(config: Partial<WidgetConfig>) {
    Object.assign(this.config, config)
    this.render()
  }
}

// ── Auto-init from data attributes ──────────────────────────────────
function autoInit() {
  const scripts = document.querySelectorAll('script[data-token]')
  scripts.forEach(script => {
    const el = script as HTMLScriptElement
    const config: WidgetConfig = {
      token: el.dataset.token!,
      apiUrl: el.dataset.apiUrl,
      wsUrl: el.dataset.wsUrl,
      themeColor: el.dataset.themeColor,
      position: el.dataset.position as 'bottom-right' | 'bottom-left',
      welcomeMessage: el.dataset.welcomeMessage,
      debug: el.dataset.debug === 'true',
    }
    widgetInstance = new ChatbotForEveryoneWidget(config)
  })
}

// ── Public API ───────────────────────────────────────────────────────

export function init(config: WidgetConfig): ChatbotForEveryoneWidget {
  if (widgetInstance) {
    widgetInstance.log('Widget already initialized — call destroy() first to re-init')
    return widgetInstance
  }
  widgetInstance = new ChatbotForEveryoneWidget(config)
  return widgetInstance
}

export function destroy(): void {
  widgetInstance?.destroy()
}

// ── IIFE mount for script tag ────────────────────────────────────────
declare global {
  interface Window {
    ChatbotForEveryone: {
      init: typeof init
      destroy: typeof destroy
      Widget: typeof ChatbotForEveryoneWidget
    }
    CFEWidget: typeof init
    cfeConfig: WidgetConfig
  }
}

if (typeof window !== 'undefined') {
  window.ChatbotForEveryone = { init, destroy, Widget: ChatbotForEveryoneWidget }
  window.CFEWidget = init

  // Auto-init from data attributes
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', autoInit)
  } else {
    autoInit()
  }

  // Also support window.cfeConfig
  if (window.cfeConfig) {
    init(window.cfeConfig)
  }
}

// CSS injection for animations
if (typeof document !== 'undefined') {
  const style = document.createElement('style')
  style.textContent = `
    @keyframes cfeSlideUp { from { opacity: 0; transform: translateY(16px); } to { opacity: 1; transform: translateY(0); } }
    #cfe-input:focus { border-color: var(--cfe-color, #2563eb) !important; }
  `
  document.head.appendChild(style)
}

export default { init, destroy, Widget: ChatbotForEveryoneWidget }