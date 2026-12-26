import torch,sys,json,gc,time,os,subprocess
import pathlib
M=os.environ.get("SV_MODEL",str(pathlib.Path.home()/"sv-model"));dt=torch.bfloat16
STYLE="flat vector illustration, 2d motion graphics explainer animation style, minimalist geometric shapes, smooth flat colors, soft gradients, no outlines, deep navy blue night palette, simple cartoon characters with small dot eyes, clean adobe illustrator art, sinister eerie horror mood, menacing silhouettes, dark shadows"
NEG="cute, friendly, kawaii, smiling monster, big round cartoon eyes, childish, photorealistic, photo, realistic, 3d render, unreal engine, cgi, detailed skin, comic book, ink, hatching, line art, thick outlines, sketch, painterly, anime, chibi, text, letters, watermark, signature, speech bubble, frame, border, nude, gore, blood, deformed hands, extra fingers, extra limbs, duplicate person, blurry"
W,H=768,1344
def enc(jobs):
    from diffusers import StableDiffusionXLPipeline as P
    p=P.from_pretrained(M,variant="fp16",torch_dtype=dt,unet=None,vae=None)
    with torch.no_grad():torch.save([p.encode_prompt((STYLE+", "+j["p"] if j.get("sf") else j["p"]+", "+STYLE),device="cpu",negative_prompt=j.get("n","")+NEG,do_classifier_free_guidance=True) for j in jobs],"emb.pt")
def unet(jobs,steps=8,cfg=2.0):
    from diffusers import UNet2DConditionModel as U,DPMSolverMultistepScheduler as S
    from safetensors import safe_open
    from accelerate import init_empty_weights
    from accelerate.utils import set_module_tensor_to_device as put
    with init_empty_weights():u=U.from_config(U.load_config(M+"/unet"))
    f=M+"/unet/diffusion_pytorch_model.fp16.safetensors"
    with safe_open(f,"pt") as z:names=list(z.keys())
    for i in range(0,len(names),60):
        with safe_open(f,"pt") as z:
            for n in names[i:i+60]:put(u,n,"cpu",value=z.get_tensor(n).to(dt),dtype=dt)
        gc.collect()
    u.eval();E=torch.load("emb.pt");torch.set_num_threads(2)
    with torch.inference_mode():
        for j,(a,b,c,d) in zip(jobs,E):
            if os.path.exists(j["o"]+".pt") or os.path.exists(j["o"]):continue
            t0=time.time();s=S.from_pretrained(M,subfolder="scheduler",use_karras_sigmas=True,algorithm_type="sde-dpmsolver++");s.set_timesteps(steps)
            g=torch.Generator().manual_seed(j["s"]);x=torch.randn(1,4,H//8,W//8,generator=g)*s.init_noise_sigma
            ids=torch.tensor([[H,W,0,0,H,W]],dtype=dt)
            for t in s.timesteps:
                q=s.scale_model_input(x,t).to(dt)
                o=[u(q,t,encoder_hidden_states=e,added_cond_kwargs=dict(text_embeds=p,time_ids=ids)).sample.float() for e,p in((b,d),(a,c))]
                x=s.step(o[0]+cfg*(o[1]-o[0]),t,x,generator=g).prev_sample
            torch.save(x,j["o"]+".pt");print(j["o"],round(time.time()-t0),"s",flush=True)
def vae(jobs):
    from diffusers import AutoencoderKL as A
    from PIL import Image
    v=A.from_pretrained(M,subfolder="vae",variant="fp16",torch_dtype=dt);v.enable_tiling()
    for j in jobs:
        if not os.path.exists(j["o"]+".pt"):continue
        with torch.inference_mode():y=v.decode(torch.load(j["o"]+".pt").to(dt)/v.config.scaling_factor).sample[0].float()
        Image.fromarray(((y.clamp(-1,1)+1)*127.5).byte().permute(1,2,0).numpy()).save(j["o"]);os.remove(j["o"]+".pt")
if __name__=="__main__":
    if len(sys.argv)>2:globals()[sys.argv[2]]([dict(p=c['prompt'],s=c['seed'],o=f'p{i}.png',sf=1) for i,c in enumerate(json.load(open(sys.argv[1]))['scenes'])])
    else:
        for k in("enc","unet","vae"):subprocess.run([sys.executable,__file__,sys.argv[1],k],check=True)
