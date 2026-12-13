# 1. SNS topics: Central alert 
resource "aws_sns_topic" "alerts" {
  name = "opsticket-alerts"
}

# 2. CloudWatch Alarm: High CPU on EC2 Web Server (> 80% for 2 consecutive minutes)
resource "aws_cloudwatch_metric_alarm" "ec2_high_cpu" {
  alarm_name          = "opsticket-ec2-high-cpu"
  alarm_description   = "Triggers when OpsTicket EC2 CPU exceeds 80% for 2 minutes"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "CPUUtilization"
  namespace           = "AWS/EC2"
  period              = 60
  statistic           = "Average"
  threshold           = 80
  alarm_actions       = [aws_sns_topic.alerts.arn]
  ok_actions          = [aws_sns_topic.alerts.arn]

  dimensions = {
    InstanceId = aws_instance.web.id
  }
}

# 3. CloudWatch Alarm: EC2 Hardware / OS Status Check Failed
resource "aws_cloudwatch_metric_alarm" "ec2_status_check" {
  alarm_name          = "opsticket-ec2-status-check-failed"
  alarm_description   = "Triggers if EC2 system or instance status check fails"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "StatusCheckFailed"
  namespace           = "AWS/EC2"
  period              = 60
  statistic           = "Maximum"
  threshold           = 0
  alarm_actions       = [aws_sns_topic.alerts.arn]
  ok_actions          = [aws_sns_topic.alerts.arn]

  dimensions = {
    InstanceId = aws_instance.web.id
  }
}