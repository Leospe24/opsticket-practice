output "website_url" {
  description = "Public HTTP URL of the OpsTicket web application"
  value       = "http://${aws_instance.web.public_ip}"
}