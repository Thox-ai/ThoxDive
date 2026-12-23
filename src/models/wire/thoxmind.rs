//! ThoxMind answers the shared named questions on the device and adds a
//! calibrated gate to every answer. Requests are text-only and never leave
//! the configured device: no images, no peer hop.
use crate::control::{Action, ActionBlockStep, Update};
use crate::models::{ModelError, motor::vision::Http, wire::systemone};
use serde_json::{Value, json};

/// What ThoxMind may read of the text an action types. Set per provider as
/// `typed_text`.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum TypedText {
    /// The text is part of the action ThoxMind reads on the device.
    #[default]
    Read,
    /// The text never reaches ThoxMind. Every typed entry goes to review.
    Withhold,
}

/// Logged, without the text, when a typed entry goes to review unread.
pub const TYPED_TEXT_WITHHELD: &str = "Typed text was withheld from the reviewer";

impl TypedText {
    pub fn from_name(name: &str) -> Option<Self> {
        match name {
            "read" => Some(Self::Read),
            "withhold" => Some(Self::Withhold),
            _ => None,
        }
    }

    /// Whether this action enters text the reviewer may not read: a type
    /// action, a type step in a block, or a paste that carries its own text.
    /// Clicks and key presses carry no typed text.
    pub(in crate::models) fn withholds(self, update: &Update) -> bool {
        self == Self::Withhold
            && match update {
                Update::Ready(Action::Text(_)) => true,
                Update::Block(block) => block
                    .steps()
                    .iter()
                    .any(|step| matches!(step, ActionBlockStep::TypeText { .. })),
                Update::SemanticAction { intent, target, .. } => {
                    intent.eq_ignore_ascii_case("clipboard_paste") && !target.is_empty()
                }
                _ => false,
            }
    }
}

pub(in crate::models) async fn send(
    http: &Http,
    mut state: Value,
    images: Vec<String>,
) -> Result<Value, ModelError> {
    // The engine scores text. Answering a visual question from text alone
    // would look like evidence, so refuse instead of dropping the frames.
    if !images.is_empty() {
        return Err(ModelError::Config(
            "ThoxMind decisions are text-only".into(),
        ));
    }
    let named = systemone::named(&mut state)?;
    // `pin_state` off: the engine keeps no copy of the state for a later
    // request. The action text is read once and dropped.
    let mut body = json!({
        "state":state,
        "questions":named,
        "escalate":"never",
        "constraints":{"locality":"device_only"},
        "pin_state":false
    });
    if let Some(model) = http.model.as_deref().filter(|m| !m.trim().is_empty()) {
        body["model"] = json!(model);
    }
    http.post("/thoxmind", body).await
}

/// An answer counts only when ThoxMind says a machine may act on it: the
/// answer's gate passed, on the device that was asked, and the reply is
/// marked `automation_eligible`. ThoxMind sets that mark only for a learned
/// model whose calibration binding verified and whose evidence was complete,
/// so scripted scores and an unverified calibration never clear an action.
/// `escalate` and `abstain` mean the distribution did not clear that device's
/// thresholds. A reply placed anywhere but `local` broke the request's
/// `device_only` constraint and is not trusted.
pub(in crate::models) fn cleared(reply: &Value, name: &str) -> bool {
    reply["answers"][name]["gate"]["verdict"] == "pass"
        && reply["decided_by"]["placement"] == "local"
        && reply["automation_eligible"] == true
}
