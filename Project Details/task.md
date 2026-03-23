# Stage 4: User Interface Implementation

## Phase 1: Foundation
- [ ] Add `customtkinter` to [requirements.txt](file:///d:/Voice%20Assistant/Agentic%20AI/requirements.txt)
- [ ] Install `customtkinter` via pip
- [ ] Create `src/utils/events.py` for Thread-safe Queue communication

## Phase 2: UI Development
- [ ] Create `src/ui/app.py`
- [ ] Build Main Window layout (Dark theme, status indicator, scrolling chat log)
- [ ] Implement polling mechanism (`.after()`) to read from the event queue

## Phase 3: Core Logic Integration
- [ ] Refactor [main.py](file:///d:/Voice%20Assistant/Agentic%20AI/main.py) into an `assistant_loop` function
- [ ] Inject `EventManager` publish calls into the assistant loop for state changes (Listening, Thinking, Speaking)
- [ ] Inject `EventManager` publish calls into the LLM/Tools logic for chat logs
- [ ] Start UI thread as main application, and spawn Assistant loop as `daemon` thread

## Phase 4: Verification
- [ ] Test UI startup and responsiveness
- [ ] Verify Assistant audio loop still works without blocking the UI
- [ ] Verify State indicators update correctly
