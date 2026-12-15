// Read only shared D3D11 textures created by our own CSP filming app.
// Use process-scoped Windows audio loopback for the same local AC child.
// No desktop capture, microphone capture or audio setting changes.
#define NOMINMAX
#include <windows.h>
#include <wrl.h>
#include <wrl/implements.h>
#include <d3d11.h>
#include <audioclient.h>
#include <audioclientactivationparams.h>
#include <mmdeviceapi.h>
#include <mfapi.h>
#include <cstdio>
#include <array>
#include <atomic>
#include <thread>
#include <string>
#include <vector>
#include <cstdint>
using Microsoft::WRL::ComPtr;
#define EXPORT extern "C" __declspec(dllexport)
static ComPtr<ID3D11Device> dev;
static ComPtr<ID3D11DeviceContext> ctx;
static std::array<ComPtr<ID3D11Texture2D>,16> tex;
static ComPtr<ID3D11Texture2D> stage;
static unsigned width,height;
EXPORT void shutdownFrame(){
  stage.Reset();
  for(auto& t:tex)t.Reset();
  ctx.Reset();dev.Reset();
}
EXPORT HRESULT initFrame(const uint32_t* handles, unsigned count, unsigned w, unsigned h){
  if(!handles||count>tex.size()||!w||!h||w>8192||h>4320||!count)return E_INVALIDARG;
  shutdownFrame();
  width=w;height=h;
  auto result=D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,nullptr,0,
                        D3D11_SDK_VERSION,&dev,nullptr,&ctx);
  if(FAILED(result))return result;
  D3D11_TEXTURE2D_DESC desc={};
  for(unsigned i=0;i<count;i++){
    if(!handles[i])return E_INVALIDARG;
    result=dev->OpenSharedResource(reinterpret_cast<HANDLE>(uintptr_t(handles[i])),
                     IID_PPV_ARGS(tex[i].GetAddressOf()));
    if(FAILED(result))return result;
    tex[i]->GetDesc(&desc);
    if(desc.Width!=w||desc.Height!=h||desc.Format!=DXGI_FORMAT_R8G8B8A8_UNORM||desc.MipLevels!=1
       ||desc.ArraySize!=1||desc.SampleDesc.Count!=1)return E_UNEXPECTED;
  }
  desc.Usage=D3D11_USAGE_STAGING;
  desc.BindFlags=0;desc.MiscFlags=0;
  desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
  return dev->CreateTexture2D(&desc,nullptr,&stage);
}
EXPORT HRESULT readFrame(uint32_t index, unsigned char *mem, unsigned stride, unsigned rows){
  if(index>=tex.size()||!tex[index]||!stage||!mem||stride<width*4||rows!=height)return E_INVALIDARG;
  ctx->CopyResource(stage.Get(),tex[index].Get());
  D3D11_MAPPED_SUBRESOURCE map{};
  auto result=ctx->Map(stage.Get(),0,D3D11_MAP_READ,0,&map);
  if(FAILED(result))return result;
  if(map.RowPitch==stride)memcpy(mem,map.pData,size_t(stride)*height);
  else for(unsigned i=0;i<height;i++)
      memcpy(mem+size_t(i)*stride,reinterpret_cast<const unsigned char *>(map.pData)+size_t(i)*map.RowPitch,width*4);
  ctx->Unmap(stage.Get(),0);
  return S_OK;
}
using namespace Microsoft::WRL;
struct Activation final: RuntimeClass<RuntimeClassFlags<ClassicCom>,IActivateAudioInterfaceCompletionHandler,FtmBase> {
  HANDLE done=CreateEventW(nullptr,TRUE,FALSE,nullptr);
  ComPtr<IAudioClient> client;
  HRESULT result=E_FAIL;
  ~Activation(){if(done)CloseHandle(done);}
  HRESULT STDMETHODCALLTYPE ActivateCompleted(IActivateAudioInterfaceAsyncOperation* op) override {
    ComPtr<IUnknown> unknown;
    HRESULT hr=op->GetActivateResult(&result,&unknown);
    if(FAILED(hr))result=hr;
    if(SUCCEEDED(result))result=unknown.As(&client);
    SetEvent(done);return S_OK;
  }
};
static std::atomic<bool> stop{false};
static std::atomic<long> status{E_PENDING};
static std::thread audio;
static double clockvalue(){
    LARGE_INTEGER tick,div;
    QueryPerformanceFrequency(&div);QueryPerformanceCounter(&tick);
    return double(tick.QuadPart)/div.QuadPart;
}
static HRESULT collect(DWORD pid,FILE* pcm,FILE* log){
    ComPtr<Activation> result=Make<Activation>();
    if(!result||!result->done)return E_FAIL;
    AUDIOCLIENT_ACTIVATION_PARAMS opt{};
    opt.ActivationType=AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK;
    opt.ProcessLoopbackParams.TargetProcessId=pid;
    opt.ProcessLoopbackParams.ProcessLoopbackMode=PROCESS_LOOPBACK_MODE_INCLUDE_TARGET_PROCESS_TREE;
    PROPVARIANT v{};v.vt=VT_BLOB;
    v.blob.cbSize=sizeof(opt);v.blob.pBlobData=reinterpret_cast<BYTE*>(&opt);
    ComPtr<IActivateAudioInterfaceAsyncOperation> operation;
    HRESULT hr=ActivateAudioInterfaceAsync(VIRTUAL_AUDIO_DEVICE_PROCESS_LOOPBACK,__uuidof(IAudioClient),&v,result.Get(),&operation);
    if(FAILED(hr))return hr;
    if(WaitForSingleObject(result->done,5000)!=WAIT_OBJECT_0)return E_ABORT;
    if(FAILED(result->result))return result->result;
    auto client=result->client.Get();
    WAVEFORMATEX fmt={WAVE_FORMAT_PCM,2,48000,192000,4,16,0};
    DWORD flags=AUDCLNT_STREAMFLAGS_LOOPBACK|AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM|AUDCLNT_STREAMFLAGS_SRC_DEFAULT_QUALITY;
    hr=client->Initialize(AUDCLNT_SHAREMODE_SHARED,flags,2000000,0,&fmt,nullptr);
    if(FAILED(hr))return hr;
    ComPtr<IAudioCaptureClient> source;
    hr=client->GetService(IID_PPV_ARGS(source.GetAddressOf()));
    if(FAILED(hr))return hr;
    std::vector<BYTE> silent(192000);
    fprintf(log,"start_sample,samples,qpc_audio,qpc_retrieved,flags,position\n");
    unsigned long long cursor=0;
    hr=client->Start();
    if(FAILED(hr))return hr;
    status=S_OK;
    const double begin=clockvalue();
    while(!stop.load() && clockvalue()-begin<240.){
        UINT32 count=0;
        hr=source->GetNextPacketSize(&count);
        if(FAILED(hr))break;
        if(!count){Sleep(2);continue;}
        BYTE* data=nullptr;
        DWORD state=0;UINT64 pos=0,at=0;
        hr=source->GetBuffer(&data,&count,&state,&pos,&at);
        if(FAILED(hr))break;
        if(!count){Sleep(2);continue;}
        if(count>48000){hr=E_FAIL;source->ReleaseBuffer(count);break;}
        auto bytes=(state&AUDCLNT_BUFFERFLAGS_SILENT)?silent.data():data;
        fprintf(log,"%llu,%u,%.9f,%.9f,%u,%llu\n",cursor,count,double(at)*1e-7,clockvalue(),state,pos);
        bool ok=bytes&&fwrite(bytes,4,count,pcm)==count;
        cursor+=count;
        hr=source->ReleaseBuffer(count);
        if(!ok){hr=E_FAIL;break;}
        if(FAILED(hr))break;
    }
    client->Stop();
    return cursor||FAILED(hr)?hr:E_FAIL;
}
EXPORT HRESULT beginSound(DWORD pid,const wchar_t *path,const wchar_t *times){
    if(!pid||audio.joinable())return E_INVALIDARG;
    // Restrict capture to a direct AC child of this filming process.
    HANDLE h=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,pid);
    if(!h)return E_ACCESSDENIED;
    WCHAR exe[32768];DWORD len=32768;
    bool valid=QueryFullProcessImageNameW(h,0,exe,&len)&&len>8&&!_wcsicmp(exe+len-8,L"\\acs.exe");
    CloseHandle(h);
    if(!valid)return E_ACCESSDENIED;
    stop=false;status=E_PENDING;
    std::wstring p(path),q(times);
    audio=std::thread([pid,p,q]{
        HRESULT hr=CoInitializeEx(nullptr,COINIT_MULTITHREADED);
        if(FAILED(hr)){status=hr;return;}
        FILE* pcm=_wfopen(p.c_str(),L"wbx");
        FILE* times=_wfopen(q.c_str(),L"wbx");
        hr=pcm&&times?collect(pid,pcm,times):E_ACCESSDENIED;
        if(pcm)fclose(pcm);
        if(times)fclose(times);
        CoUninitialize();
        status=hr;
    });
    for(int i=0;i<3400&&status==E_PENDING;i++)Sleep(2);
    if(status!=S_OK){stop=true;audio.join();return status;}
    return S_OK;
}
EXPORT HRESULT finishSound(){
    stop=true;
    if(audio.joinable())audio.join();
    return status;
}
