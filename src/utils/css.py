from nicegui import ui

CSS: str = """

.video-row:hover {
    background-color: #4e5054;
    color: #ffffff;
}
.video-row.is-selected,
.video-row.is-selected:hover {
    background-color: #3b82f6;
    color: #ffffff;
}

.fit-textarea {
    flex: 1 1 0% !important;
    min-height: 0 !important;
}
.fit-textarea .q-field__inner,
.fit-textarea .q-field__control,
.fit-textarea .q-field__control-container,
.fit-textarea textarea.q-field__native {
    height: 100% !important;
    min-height: 0 !important;
    resize: none !important;
    padding-top: 2px !important;
    color: #ffffff !important;
    caret-color: #ffffff !important;
}
.fit-textarea textarea.q-field__native::placeholder {
    color: rgba(255, 255, 255, 0.5) !important;
}
.fit-textarea .q-field__control,
.fit-textarea .q-field__control:before,
.fit-textarea .q-field__control:after,
.fit-textarea.q-field--focused .q-field__control,
.fit-textarea.q-field--focused .q-field__control:before,
.fit-textarea.q-field--focused .q-field__control:after,
.fit-textarea textarea.q-field__native:focus {
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
}

.nicegui-scroll-area .q-scrollarea__content {
    padding: 4px 8px !important;
    gap: 0 !important;
    box-sizing: border-box;
}

.q-scrollarea__thumb--v {
    width: 4px !important;
    border-radius: 3px;
}
.q-scrollarea__thumb--h {
    height: 4px !important;
    border-radius: 3px;
}

.premiere-input .q-field__control,
.premiere-input .q-field__native,
.premiere-input .q-field__marginal {
  height: 20px !important;
  min-height: 20px !important;
  padding: 0 1px !important;
}
.premiere-input input[type=number]::-webkit-inner-spin-button,
.premiere-input input[type=number]::-webkit-outer-spin-button {
  -webkit-appearance: none;
  margin: 0;
}
.premiere-input input[type=number] {
  -moz-appearance: textfield;
}
"""


def load_css():
    ui.add_css(CSS)
