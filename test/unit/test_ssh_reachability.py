# *******************************************************************************
# Copyright (c) 2026 Contributors to the Eclipse Foundation
#
# See the NOTICE file(s) distributed with this work for additional
# information regarding copyright ownership.
#
# This program and the accompanying materials are made available under the
# terms of the Apache License Version 2.0 which is available at
# https://www.apache.org/licenses/LICENSE-2.0
#
# SPDX-License-Identifier: Apache-2.0
# *******************************************************************************

import sys
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from score.itf.plugins.hardware.hardware_target import HardwareTarget

# The package re-exports a hardware_target() function that shadows the module of the same name.
hardware_target_module = sys.modules[HardwareTarget.__module__]


@pytest.fixture
def board():
    config = SimpleNamespace(host="192.0.2.10", ssh_port=22, reboot_command="reboot", reboot_timeout_s=10)
    return HardwareTarget(config)


def test_get_ip_returns_the_ssh_host(board):
    assert board.get_ip() == "192.0.2.10"


def test_is_reachable_when_ssh_connects(board, monkeypatch):
    @contextmanager
    def ssh(**_):
        yield object()

    monkeypatch.setattr(board, "ssh", ssh)
    assert board.is_reachable()


def test_is_not_reachable_when_ssh_fails(board, monkeypatch):
    def ssh(**_):
        raise ConnectionError("no route to host")

    monkeypatch.setattr(board, "ssh", ssh)
    assert not board.is_reachable()


def test_restart_waits_for_the_board_to_go_down_and_come_back(board, monkeypatch):
    probes = iter([True, False, False, True])
    monkeypatch.setattr(board, "execute", lambda command: (0, b""))
    monkeypatch.setattr(board, "is_reachable", lambda timeout: next(probes))
    monkeypatch.setattr(hardware_target_module.time, "sleep", lambda _: None)

    board.restart()

    assert next(probes, None) is None


def test_restart_fails_when_the_board_does_not_come_back(board, monkeypatch):
    monkeypatch.setattr(board, "execute", lambda command: (0, b""))
    monkeypatch.setattr(board, "is_reachable", lambda timeout: False)
    clock = iter(range(0, 1000, 5))
    monkeypatch.setattr(hardware_target_module.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(hardware_target_module.time, "sleep", lambda _: None)

    with pytest.raises(RuntimeError, match="did not come back online"):
        board.restart()
