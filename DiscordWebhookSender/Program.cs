using System;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

internal static class Program {
    [STAThread] static void Main() {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new SenderForm());
    }
}
internal class SenderForm : Form {
    TextBox webhook, message, titleBox, descBox, colorBox, fileBox;
    CheckBox useEmbed; Label status; Button send;
    public SenderForm() {
        Text="Discord Webhook Sender"; Size=new Size(700,570); MinimumSize=new Size(650,570);
        StartPosition=FormStartPosition.CenterScreen; Font=new Font("Segoe UI",9F);
        BackColor=Color.FromArgb(30,31,36); ForeColor=Color.White;
        Controls.Add(new Label { Text="DISCORD WEBHOOK SENDER", Font=new Font("Segoe UI",15F,FontStyle.Bold), ForeColor=Color.White, Location=new Point(20,15), Size=new Size(620,32) });
        AddLabel("URL del webhook",20,62); webhook=AddBox(150,59,510,26); webhook.UseSystemPasswordChar=true;
        AddLabel("Mensaje",20,101); message=AddBox(150,98,510,78,true);
        useEmbed=new CheckBox { Text="Incluir embed", Location=new Point(150,184), AutoSize=true, ForeColor=Color.White }; Controls.Add(useEmbed);
        AddLabel("Título",20,218); titleBox=AddBox(150,215,510,26);
        AddLabel("Descripción",20,255); descBox=AddBox(150,252,510,76,true);
        AddLabel("Color HEX",20,339); colorBox=AddBox(150,336,130,26); colorBox.Text="#5865F2";
        AddLabel("Archivo",20,379); fileBox=AddBox(150,376,395,26);
        Button browse=new Button { Text="Examinar...", Location=new Point(555,374), Size=new Size(105,30) };
        browse.Click+=(s,e)=>{ using(OpenFileDialog d=new OpenFileDialog()){ d.Title="Selecciona un archivo"; if(d.ShowDialog()==DialogResult.OK) fileBox.Text=d.FileName; } }; Controls.Add(browse);
        send=new Button { Text="ENVIAR", Location=new Point(150,425), Size=new Size(150,42), BackColor=Color.FromArgb(88,101,242), ForeColor=Color.White, FlatStyle=FlatStyle.Flat };
        send.Click+=async(s,e)=>await SendMessage(); Controls.Add(send);
        status=new Label { Text="Listo. Cada clic envía un nuevo mensaje.", Location=new Point(20,485), Size=new Size(640,35), ForeColor=Color.Gainsboro }; Controls.Add(status);
    }
    void AddLabel(string t,int x,int y){ Controls.Add(new Label{Text=t,Location=new Point(x,y),Size=new Size(125,24),ForeColor=Color.Gainsboro}); }
    TextBox AddBox(int x,int y,int w,int h,bool multi=false){
        TextBox t=new TextBox{Location=new Point(x,y),Size=new Size(w,h),Multiline=multi,BackColor=Color.FromArgb(45,47,53),ForeColor=Color.White,BorderStyle=BorderStyle.FixedSingle};
        if(multi)t.ScrollBars=ScrollBars.Vertical; Controls.Add(t); return t;
    }
    async Task SendMessage(){
        string url=webhook.Text.Trim(); Uri uri;
        if(!Uri.TryCreate(url,UriKind.Absolute,out uri)||uri.Scheme!="https"||
           !(uri.Host.Equals("discord.com",StringComparison.OrdinalIgnoreCase)||uri.Host.Equals("discordapp.com",StringComparison.OrdinalIgnoreCase))||
           !uri.AbsolutePath.StartsWith("/api/webhooks/",StringComparison.Ordinal)){
            MessageBox.Show("Introduce una URL válida de webhook de Discord.","Webhook no válido",MessageBoxButtons.OK,MessageBoxIcon.Warning); return;
        }
        string path=fileBox.Text.Trim();
        if(path.Length>0&&!File.Exists(path)){MessageBox.Show("No se encuentra el archivo seleccionado.");return;}
        if(String.IsNullOrWhiteSpace(message.Text)&&!useEmbed.Checked&&path.Length==0){MessageBox.Show("Escribe un mensaje, activa un embed o selecciona un archivo.");return;}
        send.Enabled=false; status.Text="Enviando...";
        try{
            string json=BuildPayload();
            using(HttpClient client=new HttpClient()){
                HttpResponseMessage response;
                if(path.Length>0){
                    using(MultipartFormDataContent form=new MultipartFormDataContent()){
                        form.Add(new StringContent(json,Encoding.UTF8,"application/json"),"payload_json");
                        ByteArrayContent f=new ByteArrayContent(File.ReadAllBytes(path));
                        f.Headers.ContentType=new MediaTypeHeaderValue("application/octet-stream");
                        form.Add(f,"files[0]",Path.GetFileName(path));
                        response=await client.PostAsync(url,form);
                    }
                }else using(StringContent body=new StringContent(json,Encoding.UTF8,"application/json")){response=await client.PostAsync(url,body);}
                string responseText=await response.Content.ReadAsStringAsync();
                if(!response.IsSuccessStatusCode)throw new Exception("Discord respondió HTTP "+(int)response.StatusCode+": "+responseText);
            }
            status.Text="Enviado correctamente. Puedes volver a pulsar ENVIAR.";
            MessageBox.Show("Mensaje enviado a Discord.","Correcto",MessageBoxButtons.OK,MessageBoxIcon.Information);
        }catch(Exception ex){status.Text="Error al enviar.";MessageBox.Show(ex.Message,"Error de envío",MessageBoxButtons.OK,MessageBoxIcon.Error);}
        finally{send.Enabled=true;}
    }
    string BuildPayload(){
        StringBuilder b=new StringBuilder("{"); bool comma=false;
        if(!String.IsNullOrWhiteSpace(message.Text)){b.Append("\"content\":\"").Append(Escape(message.Text)).Append("\"");comma=true;}
        if(useEmbed.Checked){
            int color=5793266; string hex=colorBox.Text.Trim().TrimStart('#');
            try{if(hex.Length==6)color=Convert.ToInt32(hex,16);}catch{}
            if(comma)b.Append(",");
            b.Append("\"embeds\":[{"); bool ec=false;
            if(!String.IsNullOrWhiteSpace(titleBox.Text)){b.Append("\"title\":\"").Append(Escape(titleBox.Text)).Append("\"");ec=true;}
            if(!String.IsNullOrWhiteSpace(descBox.Text)){if(ec)b.Append(",");b.Append("\"description\":\"").Append(Escape(descBox.Text)).Append("\"");ec=true;}
            if(ec)b.Append(","); b.Append("\"color\":").Append(color).Append("}]}");
        }else b.Append("}");
        return b.ToString();
    }
    static string Escape(string s){return s.Replace("\\","\\\\").Replace("\"","\\\"").Replace("\r","\\r").Replace("\n","\\n").Replace("\t","\\t");}
}