from pathlib import Path
import subprocess
import pytest
from test_bluescsi_upstream_filename_patch import build_host, sources
from patch_bluescsi_collections import patch_collections


def env_transform(env):
    env = env.replace('int ini_getbool(', 'bool use_dirs=false; std::string dirs[8];\nint ini_getbool(')
    env = env.replace('int ini_getbool(const char*,const char*,int v,const char*){return v;}', 'int ini_getbool(const char*,const char*key,int v,const char*){return std::string(key)=="ToolBoxUseImgDir"?use_dirs:v;}')
    env = env.replace('int ini_gets(const char*,const char*,const char*value,char*dst,size_t n,const char*){', 'int ini_gets(const char*section,const char*key,const char*value,char*dst,size_t n,const char*){if(std::string(key)=="ImgDir")value=dirs[std::atoi(section+4)].c_str();')
    return env


def test_collection_dispatch(tmp_path):
    exe=build_host(tmp_path/'build',True,patch_collections,env_transform,Path(__file__).parent/'fixtures/bluescsi_collections/main.cpp')
    result=subprocess.run([str(exe),str(tmp_path/'card')],capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
    assert 'PASS six targets' in result.stdout


def test_reject_unknown_and_repeated_patch():
    with pytest.raises(ValueError):patch_collections('unreviewed')
    with pytest.raises(ValueError):patch_collections(patch_collections(sources()['BlueSCSI_Toolbox.cpp']['text']))
