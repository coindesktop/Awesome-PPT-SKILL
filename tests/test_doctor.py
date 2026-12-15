from pptkit import __version__, doctor


def test_doctor_tells_a_missing_an_old_and_a_current_skill_apart(tmp_path):
    dest = tmp_path / 'ppt'
    ok, line = doctor._skill(dest)
    assert not ok and 'pptkit install-skill' in line

    assert __version__ in doctor.install_skill(dest)
    assert (dest / doctor.STAMP).read_text(encoding='utf-8').strip() == __version__
    ok, line = doctor._skill(dest)
    assert ok, line

    (dest / 'SKILL.md').write_text('예전 판', encoding='utf-8')
    (dest / doctor.STAMP).write_text('0.1.0', encoding='utf-8')
    ok, line = doctor._skill(dest)
    assert not ok and '0.1.0판' in line and 'SKILL.md' in line and 'pptkit install-skill' in line


def test_doctor_report_lists_every_check_and_its_fix(tmp_path):
    text, ok = doctor.report(tmp_path / 'none')
    assert not ok  # no skill installed there
    lines = text.splitlines()
    assert lines[0] == 'pptkit doctor' and '고칠 것' in lines[-1]
    for word in ('Claude 스킬', '프로필'):
        assert any(word in line for line in lines), word
    assert all(' → ' in line for line in lines if line.startswith('  ✗ '))
