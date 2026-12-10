from datetime import timedelta
import pytest
from conftest import duplicate_pair, approve, FIXED_NOW
from notifications.activation_handler import action_uri, enqueue, parse_activation


@pytest.mark.parametrize('with_request', [False, True])
def test_native_adapter_submits_informational_and_actionable_toasts(system, monkeypatch, with_request):
    import sys
    from types import SimpleNamespace
    from notifications.windows_toast import WindowsToast
    sent = []
    class Toast:
        def __init__(self, text):
            self.text = text
            self.actions = []
        def AddAction(self, action):
            self.actions.append(action)
    monkeypatch.setitem(sys.modules, 'windows_toasts', SimpleNamespace(
        Toast=Toast, ToastButton=lambda label, launch: (label, launch),
        InteractableWindowsToaster=lambda *args: SimpleNamespace(show_toast=sent.append)))
    request = {'id': 'a' * 32, 'token': 'b' * 43} if with_request else None
    assert WindowsToast().send('Test', 'Synthetic message', request, [('Keep', 'keep')])
    assert len(sent) == 1
    assert len(sent[0].actions) == int(with_request)


def test_stop_while_stopped_does_not_poison_next_start(system, monkeypatch):
    from main import main
    monkeypatch.setattr('main.Config', lambda path: system.config)
    assert main(['--stop']) == 0
    assert not system.db.all("SELECT * FROM action_inbox WHERE action='stop'")


@pytest.mark.parametrize('arguments', [
    ['--config', 'trusted.yaml', '--activate', 'clawsweep-ai://action', '--config', 'untrusted.yaml'],
    ['--activate', 'clawsweep-ai://action', '--download-models'],
    ['--activate', 'invalid'],
])
def test_protocol_argument_injection_rejected_before_config(monkeypatch, arguments):
    from main import main
    def forbidden(*args):
        raise AssertionError('Malformed activation must not read config')
    monkeypatch.setattr('main.Config', forbidden)
    assert main(arguments) == 2


def test_request_specific_action(system):
    request, _ = duplicate_pair(system)
    uri = action_uri(request['id'], 'approve', request['token'])
    assert enqueue(system.db, uri)
    assert not enqueue(system.db, uri)
    action = system.db.one('SELECT * FROM action_inbox')
    assert action['request_id'] == request['id']
    assert system.db.one('SELECT * FROM cleanup_requests')['status'] == 'PENDING_APPROVAL'


def test_open_garbage_can_be_repeated_after_handling(system):
    from core.time_utils import stamp
    request, _ = duplicate_pair(system)
    uri = action_uri(request['id'], 'open', request['token'])
    assert enqueue(system.db, uri)
    assert not enqueue(system.db, uri)
    system.db.execute("UPDATE action_inbox SET handled_at=? WHERE action='open'", (stamp(),))
    assert enqueue(system.db, uri)


def test_stale_token_rejected(system):
    request, _ = duplicate_pair(system)
    approve(system, request)
    assert not enqueue(system.db, action_uri(request['id'], 'approve', request['token']))
    assert not system.consent.apply(request['id'], 'approve', request['token'], FIXED_NOW + timedelta(hours=1))


def test_unrelated_request_rejected(system):
    request, _ = duplicate_pair(system)
    assert not enqueue(system.db, action_uri('f' * 32, 'approve', request['token']))
    assert not enqueue(system.db, action_uri(request['id'], 'approve', 'z' * 43))


@pytest.mark.parametrize('uri', ['https://action?x=1', 'clawsweep-ai://evil',
    'clawsweep-ai://action?request=../&action=approve&token=x',
    'clawsweep-ai://action?request=' + 'a'*32 + '&action=approve&token=' + 'x'*43 + '&action=keep',
    'clawsweep-ai://action?request=' + 'a'*32 + '&action=approve&token=' + 'x'*43 + '#bad'])
def test_malformed_activations(uri):
    with pytest.raises(ValueError):
        parse_activation(uri)
