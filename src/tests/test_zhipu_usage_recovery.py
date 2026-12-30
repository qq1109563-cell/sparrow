"""Saved Zhipu OAuth login and quota recovery tests."""
from __future__ import annotations

import pytest
from src import oauth_manager as om, oauth_errors, state_db
from src.oauth.zhipu import common
from src.tests.test_zhipu_provider import account_env, credential












@pytest.mark.parametrize("kind,expected", [("project_required", "重试初始化"),
    ("creation_confirmation_required", "自动取得专用模型 Key"), ("network", "网络请求"), ("timeout", "超时")])
def test_zhipu_typed_errors_do_not_misreport_configuration_or_network_as_login_expiry(kind, expected):
    result = oauth_errors.describe_oauth_error(common.ZhipuError("request", kind), provider="zhipu", operation="fetch_usage")
    assert expected in result.title + result.reason + result.action
    assert not result.auth_error
    assert "如果持续失败，请重新登录" not in result.action
    assert "具体原因已记录到日志" not in result.reason


def test_default_personal_project_prefers_default_org_then_default_project():
    from src.oauth.zhipu.auth import default_personal_project
    def choice(org, project, org_name="", project_name="", scope="personal"):
        return {"organization_id": org, "project_id": project, "organization_name": org_name,
                "project_name": project_name, "plan_scope": scope}
    choices = [choice("team", "t", "默认机构", "默认项目", "team"),
               choice("first", "p", "other", "默认项目"),
               choice("default", "first", "默认机构", "other"),
               choice("default", "wanted", "默认机构", "默认项目")]
    assert default_personal_project(choices)["project_id"] == "wanted"
    assert default_personal_project(choices[:2])["organization_id"] == "first"
    with pytest.raises(common.ZhipuError, match="personal_project_missing"):
        default_personal_project(choices[:1])
