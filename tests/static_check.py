#!/usr/bin/env python3
"""Structural checks; requires PyYAML. Does not execute Docker or use credentials."""
from pathlib import Path
import subprocess
import yaml

root = Path(__file__).resolve().parents[1]
load = lambda name: yaml.safe_load((root / name).read_text())
base = load('compose.yaml')
services = base['services']
assert set(services) == {'agent', 'ui', 'relay', 'freellmapi'}
agent = services['agent']
assert agent['read_only'] and agent['cap_drop'] == ['ALL']
assert 'no-new-privileges:true' in agent['security_opt']
assert agent['networks'] == ['lab-internal'] and 'ports' not in agent
assert set(agent['volumes']) == {
    './workspace:/workspace:rw', './runtime/agent-home:/home/lab:rw',
    './config/harness.patch.yml:/opt/lab/harness.patch.yml:ro'}
assert set(services['relay']['networks']) == {'lab-internal','inference-backend'}
assert set(services['freellmapi']['networks']) == {'inference-backend','provider-egress'}
assert base['networks']['lab-internal']['internal'] is True
assert base['networks']['inference-backend']['internal'] is True
assert all(x.startswith('127.0.0.1:') for s in services.values() for x in s.get('ports', []))
assert not services['ui'].get('volumes')
assert not any(s.get('privileged') or s.get('network_mode') == 'host' for s in services.values())
assert load('compose.internet.yaml')['services']['agent']['networks'] == ['lab-internal','agent-egress']
assert load('compose.fixtures.yaml')['services']['postgres']['networks'] == ['lab-internal']
patch = {row['id']:row['config'] for row in load('config/harness.patch.yml')}
provider = patch['llm-pi-ai']['providers']['freellmapi']
assert provider['baseURL'] == 'http://relay:8080/v1' and provider['models'][0]['id'] == 'auto'
assert patch['agent-default-model'] == {'provider':'freellmapi','model':'auto'}
assert patch['permission']['presets']['danger-full-access']['approval'] == 'never'
assert 'ENCRYPTION_KEY' not in agent['environment']
assert agent['environment']['JAVA_HOME'] == '/opt/jdks/${LAB_JAVA:-25}'
assert agent['environment']['CARGO_HOME'] == '/home/lab/.cargo'
assert agent['environment']['GEM_HOME'] == '/home/lab/.gems'
for script in ['lab','gbgc','docker/agent/with-java','docker/agent/entrypoint.sh','tests/doctor.sh']:
    subprocess.run(['bash','-n',str(root/script)],check=True)
print('PASS: YAML parse, expected topology, mount and permission invariants, Bash syntax')
